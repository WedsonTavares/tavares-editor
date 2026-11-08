"""Perguntas no meio da etapa: o Claude pergunta, a etapa para, você responde e a mesma sessão continua."""
import json
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


def pausar_na_pergunta(tmp_path, cenarios=("pergunta", "escreve")):
    claude = ClaudeFalso(cenarios=list(cenarios))
    app, *_ = montar(tmp_path, claude=claude)
    return app, claude


def test_pergunta_do_claude_para_a_etapa_e_aparece_no_painel(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        parada = esperar(c, video, 6, "esperando_resposta")
        perguntas = c.get(f"/api/etapas/{parada['id']}/perguntas").json()["perguntas"]
        assert [(p["id"], p["recomendacao"]) for p in perguntas] == [("Q1", "Pergunta do título"), ("Q2", "Uns 90 segundos")]


def test_pergunta_chega_pelos_eventos_ao_vivo(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_resposta")

        eventos = c.get("/api/eventos", params={"depois": 0, "espera": 0}).json()["eventos"]
        assert any(e["tipo"] == "pergunta" and e["dados"]["video_id"] == video["id"] for e in eventos)


def test_perguntas_invalidas_fazem_a_etapa_falhar_e_a_fila_segue(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path, ("pergunta_invalida", "escreve"))
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        v1, v2 = criar_video(c, canal, "Um"), criar_video(c, canal, "Dois")
        rodar_roteiro(c, v1)
        rodar_roteiro(c, v2)

        assert "perguntas.json" in esperar(c, v1, 6, "falhou")["mensagem"]
        esperar(c, v2, 6, "esperando_aprovacao")


def test_responder_grava_as_respostas_e_continua_a_mesma_sessao(tmp_path):
    app, claude = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        r = c.post(f"/api/etapas/{parada['id']}/responder",
                   json={"respostas": {"Q1": "Número que surpreende", "Q2": "Uns 60 segundos"}})

        assert r.status_code == 200, r.text
        esperar(c, video, 6, "esperando_aprovacao")
        respostas = json.loads(next((Path(video["pasta"]) / "perguntas").glob("*respostas.json")).read_text(encoding="utf-8"))
        assert respostas["Q1"] == "Número que surpreende"
        retomada = claude.chamadas[1]
        assert retomada.sessao == "sessao-1" and "respostas.json" in retomada.texto
        assert not (Path(video["pasta"]) / "perguntas.json").exists()


def test_sim_aceita_todas_as_recomendacoes(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        c.post(f"/api/etapas/{parada['id']}/responder", json={"aceitar_recomendacoes": True})

        esperar(c, video, 6, "esperando_aprovacao")
        respostas = json.loads(next((Path(video["pasta"]) / "perguntas").glob("*respostas.json")).read_text(encoding="utf-8"))
        assert respostas == {"Q1": "Pergunta do título", "Q2": "Uns 90 segundos"}


def test_resposta_tem_de_cobrir_todas_as_perguntas(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        r = c.post(f"/api/etapas/{parada['id']}/responder", json={"respostas": {"Q1": "Pergunta do título"}})

        assert r.status_code == 400 and "Q2" in r.json()["detail"]
        assert etapa(c, video, 6)["estado"] == "esperando_resposta"


def test_respostas_entram_no_contexto_do_video(tmp_path):  # noqa: D103
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        c.post(f"/api/etapas/{parada['id']}/responder", json={"aceitar_recomendacoes": True})

        assert "Gancho: Pergunta do título" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_o_pedido_explica_ao_claude_como_perguntar(painel):
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))
    rodar_roteiro(painel.cliente, video)
    esperar(painel.cliente, video, 6, "esperando_aprovacao")

    assert "perguntas.json" in painel.claude.chamadas[0].texto


def test_dois_cliques_em_responder_nao_quebram_nada(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")
        url = f"/api/etapas/{parada['id']}/responder"

        with ThreadPoolExecutor(4) as ex:
            codigos = sorted(ex.map(lambda _: c.post(url, json={"aceitar_recomendacoes": True}).status_code, range(4)))

        assert codigos[0] == 200 and all(x in (200, 409) for x in codigos) and codigos.count(200) == 1


def test_sem_o_arquivo_de_perguntas_da_para_rodar_de_novo(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path, ("pergunta", "escreve"))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")
        (Path(video["pasta"]) / "perguntas.json").unlink()

        assert c.post(f"/api/etapas/{parada['id']}/rodar").status_code == 200
        esperar(c, video, 6, "esperando_aprovacao")


def test_ver_as_perguntas_nao_mexe_no_arquivo(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path, ("pergunta_invalida_depois",))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")
        (Path(video["pasta"]) / "perguntas.json").write_text("{quebrado", encoding="utf-8")

        assert c.get(f"/api/etapas/{parada['id']}/perguntas").status_code == 400
        assert (Path(video["pasta"]) / "perguntas.json").exists()


def test_respostas_registram_quem_respondeu(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        c.post(f"/api/etapas/{parada['id']}/responder", json={"aceitar_recomendacoes": True})

        assert "Respostas de Wedson" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_perguntas_pendentes_filtram_pelo_perfil(tmp_path):
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_resposta")
        outro = c.post("/api/perfis", json={"nome": "Dini", "pasta_estudio": str(tmp_path / "dini")}).json()

        assert c.get("/api/perguntas-pendentes", params={"perfil_id": outro["id"]}).json() == []


def test_o_roteiro_pergunta_antes_de_decidir_o_que_e_do_wedson(painel):
    """Pedido do Wedson em 08/11: "seria interessante se as perguntas fossem sendo feitas pela IA durante a criação pra não
    ter dúvidas, tudo via chat". O pedido do roteiro manda perguntar antes de escrever, numa rodada só e com recomendação."""
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))
    rodar_roteiro(painel.cliente, video)
    esperar(painel.cliente, video, 6, "esperando_aprovacao")

    pedido = painel.claude.chamadas[0].texto
    assert "Antes de escrever" in pedido and "pergunte" in pedido
    assert "até 4 perguntas" in pedido and "recomendacao" in pedido


def test_a_pergunta_ja_esta_no_chat_quando_a_etapa_espera_a_resposta_e_a_retomada_nao_pergunta_de_novo(tmp_path):
    from servidor.etapas import PROTOCOLO_DE_PERGUNTAS, PROTOCOLO_NA_RETOMADA
    claude = ClaudeFalso(cenarios=["pergunta", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperando = esperar(c, video, 6, "esperando_resposta")
        conversa = c.get(f"/api/videos/{video['id']}/conversa").json()
        c.post(f"/api/etapas/{esperando['id']}/responder", json={"aceitar_recomendacoes": True})
        esperar(c, video, 6, "esperando_aprovacao")

    assert [m["tipo"] for m in conversa["mensagens"]] == ["perguntas"]
    retomada = claude.chamadas[1].texto
    assert PROTOCOLO_NA_RETOMADA in retomada and PROTOCOLO_DE_PERGUNTAS not in retomada
