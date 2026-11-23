"""Quadro-chave do mapa ilustrado: o Claude escreve o projeto de cenas, o motor desenha três quadros e você aprova."""
import json
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import CANAL, criar_canal, criar_video, esperar, etapa, rodar_roteiro


def ate_o_quadro_chave(c, tmp_path):
    """Cria o vídeo, roda o roteiro e aprova: o quadro-chave entra na fila sozinho."""
    video = criar_video(c, criar_canal(c, tmp_path))
    rodar_roteiro(c, video)
    c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
    return video


def painel_do_mapa(tmp_path, cenarios=("escreve", "projeto"), motor=None):
    claude = ClaudeFalso(cenarios=list(cenarios))
    motor = motor or MotorFalso()
    app, *_ = montar(tmp_path, claude=claude, motores=motor)
    return app, claude, motor


def test_aprovar_o_roteiro_poe_o_quadro_chave_na_fila_sozinho(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        esperar(c, video, 7, "esperando_aprovacao")


def test_projeto_leva_a_voz_do_canal_e_o_motor_desenha_tres_quadros(tmp_path):
    app, _, motor = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")

        projeto = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
        assert projeto["voz"]["perfil"] == CANAL["voz"]["id"]
        assert [(m, a[0]) for m, _, a in motor.chamadas] == [("mapa", "--revisao"), ("mapa", "--quadros")]
        assert len(c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"]) == 3


PROBLEMA = {"tipo": "sobreposicao", "cena": "S02", "de": 3.0, "ate": 4.5,
            "texto": "o cartão '30.000' (S02) aparece por cima da faixa '3 MESES' (S02)."}


def test_a_ia_olha_o_que_desenhou_e_corrige_antes_da_aprovacao(tmp_path):
    """Tarefa 33: no Short 03 três cartões ficaram empilhados até o fim. Antes de você aprovar, a IA recebe as folhas
    com todas as cenas desenhadas e o que a conferência mediu, na mesma sessão, e corrige o projeto."""
    motor = MotorFalso(problemas_do_desenho=[[PROBLEMA], []])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    claude.revisoes = ["corrige"]
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        quadro = esperar(c, video, 7, "esperando_aprovacao")

        revisao = claude.revisoes_feitas[0]
        assert "quadro-chave/revisao/folha_01.jpg" in revisao.texto and PROBLEMA["texto"] in revisao.texto
        assert "Read" in revisao.ferramentas and revisao.sessao == "sessao-1"
        assert len(claude.revisoes_feitas) == 1  # corrigiu e a conferência não achou mais nada
        assert [a[0] for _, _, a in motor.chamadas] == ["--revisao", "--revisao", "--quadros"]
        projeto = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
        assert projeto["cenas"][1]["elementos"][0]["ate"] == ":acabou"
        assert projeto["voz"]["perfil"] == CANAL["voz"]["id"]  # a revisão passa de novo pela validação do painel
        assert "conferência do desenho" not in (quadro["mensagem"] or "")


def test_o_que_a_revisao_nao_resolveu_vai_junto_do_pedido_de_aprovacao(tmp_path):
    motor = MotorFalso(problemas_do_desenho=[[PROBLEMA], [PROBLEMA], [PROBLEMA], [PROBLEMA]])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    claude.revisoes = ["corrige"]
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        quadro = esperar(c, video, 7, "esperando_aprovacao")

        assert len(claude.revisoes_feitas) == 2  # duas rodadas, no máximo
        assert "conferência do desenho" in quadro["mensagem"] and PROBLEMA["texto"] in quadro["mensagem"]


def test_revisao_que_nao_muda_nada_nao_roda_de_novo(tmp_path):
    motor = MotorFalso(problemas_do_desenho=[[PROBLEMA]])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        quadro = esperar(c, video, 7, "esperando_aprovacao")

        assert len(claude.revisoes_feitas) == 1
        assert [a[0] for _, _, a in motor.chamadas] == ["--revisao", "--quadros"]
        assert PROBLEMA["texto"] in quadro["mensagem"]


PERGUNTA = {"cena": "S01", "de": 0.0, "ate": 15.1, "texto": "o país pintado (S01), Acre, fica no mapa por 15 s."}


def test_a_pergunta_do_destaque_vai_so_para_a_ia(tmp_path):
    """23/11, o vídeo 14 do Lupa no Mapa: a medida do destaque que fica demais chegava como erro em quadro certo. Agora a IA
    recebe como pergunta; sem problema medido, não há segunda rodada nem aviso na aprovação."""
    motor = MotorFalso(perguntas_do_desenho=[PERGUNTA])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    claude.revisoes = ["corrige"]
    with cliente(app) as c:
        quadro = esperar(c, ate_o_quadro_chave(c, tmp_path), 7, "esperando_aprovacao")

        assert len(claude.revisoes_feitas) == 1  # a pergunta sozinha não pede a segunda rodada
        pedido = claude.revisoes_feitas[0].texto
        assert PERGUNTA["texto"] in pedido and "não são erros" in pedido and "deixe como está" in pedido
        assert PERGUNTA["texto"] not in (quadro["mensagem"] or "")  # e não chega para você


def test_a_pergunta_nao_se_repete_na_segunda_rodada(tmp_path):
    motor = MotorFalso(problemas_do_desenho=[[PROBLEMA], [PROBLEMA], []], perguntas_do_desenho=[PERGUNTA])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    claude.revisoes = ["corrige", "nada"]
    with cliente(app) as c:
        esperar(c, ate_o_quadro_chave(c, tmp_path), 7, "esperando_aprovacao")

        assert len(claude.revisoes_feitas) == 2
        assert PERGUNTA["texto"] in claude.revisoes_feitas[0].texto
        assert PERGUNTA["texto"] not in claude.revisoes_feitas[1].texto


def test_revisao_que_estraga_o_projeto_falha_com_o_erro(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path)
    claude.revisoes = ["estraga"]
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert "projeto.json" in esperar(c, video, 7, "falhou")["mensagem"]


def test_os_quadros_abrem_na_tela(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")
        nome = c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"][0]

        r = c.get(f"/api/videos/{video['id']}/quadros/{nome}")

        assert r.status_code == 200 and r.headers["content-type"] == "image/png"


def test_quadro_fora_da_pasta_do_quadro_chave_e_recusado(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert c.get(f"/api/videos/{video['id']}/quadros/..%2Fvideo.json").status_code == 404


def test_projeto_invalido_falha_com_o_erro_em_portugues(tmp_path):
    app, *_ = painel_do_mapa(tmp_path, cenarios=("escreve", "projeto_invalido"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert "projeto.json" in esperar(c, video, 7, "falhou")["mensagem"]


def test_motor_que_falha_vira_a_mensagem_da_etapa(tmp_path):
    app, *_ = painel_do_mapa(tmp_path, motor=MotorFalso(ok=False))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert "motor parou" in esperar(c, video, 7, "falhou")["mensagem"]


def test_reprovar_o_quadro_chave_refaz_o_projeto_com_o_comentario(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path, cenarios=("escreve", "projeto", "projeto"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        quadro = esperar(c, video, 7, "esperando_aprovacao")
        c.post(f"/api/etapas/{quadro['id']}/reprovar", json={"comentario": "Câmera mais perto da Itália."})

        c.post(f"/api/etapas/{quadro['id']}/rodar")

        esperar(c, video, 7, "esperando_aprovacao")
        assert "Câmera mais perto da Itália." in claude.chamadas[2].texto
        assert list((Path(video["pasta"]) / "versoes").rglob("projeto.json"))


def test_o_pedido_traz_o_roteiro_e_a_referencia_do_motor(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")

        pedido = claude.chamadas[1].texto
        assert "Texto do roteiro." in pedido and "Projeto do motor do mapa ilustrado" in pedido


def test_quadro_chave_do_documentario_ja_esta_disponivel(painel):
    """Tarefa 14: o documentário roda pelo motor dele (o fluxo inteiro está em test_documentario.py)."""
    c = painel.cliente
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(painel.raiz / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
    canal = c.post(f"/api/nichos/{nicho['id']}/canais",
                   json={**CANAL, "nome": "Doc", "formato": "longo", "estilo": "documentario", "tipo_imagem": "foto"}).json()
    video = criar_video(c, canal)

    assert all(etapa(c, video, n)["disponivel"] for n in (7, 8, 9, 10))
