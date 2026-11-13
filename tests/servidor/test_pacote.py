"""Pacote de publicação: título, descrição e tags pelo humanizer, com o lembrete do conteúdo sintético. Nada é enviado."""
import re
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_conversa import esperar_chamadas
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar


def ate_o_pacote(c, tmp_path, antes_do_pacote=None):
    video = ate_a_narracao(c, tmp_path)
    confirmar(c, video)
    ajustes = esperar(c, video, 10, "esperando_aprovacao")
    if antes_do_pacote:  # 13/11: a ficha de SEO do canal, gravada antes de o pacote rodar
        antes_do_pacote(video)
    c.post(f"/api/etapas/{ajustes['id']}/aprovar")
    return video


def painel(tmp_path, cenario="pacote"):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", cenario])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    return app, claude


def test_aprovar_o_video_final_gera_o_pacote_sozinho(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)

        esperar(c, video, 11, "concluida")
        pacote = c.get(f"/api/videos/{video['id']}/pacote").json()
        assert pacote["titulo"] == "Como Roma acabou com os piratas em 3 meses?"
        assert pacote["tags"] == ["roma antiga", "piratas", "pompeu", "história"]
        assert any("conteúdo alterado ou sintético" in l for l in pacote["lembretes"])


def test_o_pedido_do_pacote_passa_pelo_humanizer(tmp_path):
    app, claude = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

        assert "humanizer" in claude.chamadas[2].texto


def test_titulo_maior_que_o_youtube_aceita_falha_a_etapa(tmp_path):
    app, _ = painel(tmp_path, cenario="pacote_invalido")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)

        assert "100" in esperar(c, video, 11, "falhou")["mensagem"]


def test_o_painel_nao_tem_nenhum_envio_ao_youtube():
    codigo = "\n".join(p.read_text(encoding="utf-8") for p in Path("servidor").rglob("*.py"))

    assert not re.search(r"googleapis\.com/upload|videos\.insert|youtube\.upload", codigo)


def test_pedir_correcao_no_pacote_pela_conversa_refaz_com_o_pedido_uma_vez(tmp_path):
    app, claude = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        pacote = esperar(c, video, 11, "concluida")

        r = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Título mais curto, sem o número.", "etapa_id": pacote["id"]})
        esperar_chamadas(claude, 4)
        refeito = esperar(c, video, 11, "concluida")

    assert r.status_code == 202, r.text
    refazer = claude.chamadas[3]
    assert not refazer.so_leitura and "pacote.json" in refazer.texto and "Título mais curto, sem o número." in refazer.texto
    assert refeito["comentario"] is None  # o pedido vale uma vez: refazer de novo não repete
