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


def test_respostas_entram_no_contexto_do_video(tmp_path):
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
