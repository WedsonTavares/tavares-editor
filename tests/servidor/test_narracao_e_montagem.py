"""Narração no VoiceStudio e montagem do mapa: voz confirmada, partes que dá para ouvir e refazer, prévia e final."""
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro
from tests.servidor.test_quadro_chave import ate_o_quadro_chave

DINI = {"id": "a1b2c3d4", "nome": "Dini", "idioma": "pt"}


def ate_a_narracao(c, tmp_path):
    video = ate_o_quadro_chave(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
    return video


def painel_completo(tmp_path, motor=None):
    motor = motor or MotorFalso()
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=motor)
    app.state.sistema_falso = sistema
    return app, motor, sistema


def confirmar(c, video, voz=DINI):
    return c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": voz})


def test_aprovar_o_quadro_chave_pede_a_confirmacao_da_voz(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)

        narracao = etapa(c, video, 8)
        assert narracao["estado"] == "pronta" and narracao["confirma_voz"] is True
        assert c.post(f"/api/etapas/{narracao['id']}/rodar").status_code == 409


def test_confirmar_a_voz_grava_no_projeto_e_narra_cada_cena(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)

        assert confirmar(c, video).status_code == 200

        esperar(c, video, 8, "concluida")
        import json
        projeto = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
        assert projeto["voz"]["perfil"] == "a1b2c3d4"
        partes = c.get(f"/api/videos/{video['id']}/narracao").json()["partes"]
        assert [(p["cena"], p["pronta"]) for p in partes] == [("S01", True), ("S02", True)]
        assert c.get(f"/api/videos/{video['id']}/narracao/S01.wav").headers["content-type"].startswith("audio/")


def test_voicestudio_fechado_falha_a_narracao_com_o_aviso(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        app.state.voicestudio_falso.ligado = False

        confirmar(c, video)

        assert "Abra o VoiceStudio" in esperar(c, video, 8, "falhou")["mensagem"]


def test_refazer_uma_parte_gera_so_ela_de_novo(tmp_path):
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 8, "concluida")
        esperar(c, video, 9, "concluida")
        esperar(c, video, 10, "esperando_aprovacao")  # a 10 entra sozinha depois da montagem; com ela rodando, refazer espera
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns

        r = c.post(f"/api/videos/{video['id']}/narracao/S02/refazer")

        assert r.status_code == 200, r.text
        esperar(c, video, 8, "concluida")
        assert s01.stat().st_mtime_ns == antes
        assert list((Path(video["pasta"]) / "versoes").rglob("S02.wav"))
        assert etapa(c, video, 9)["estado"] in ("desatualizada", "na_fila", "rodando", "concluida")


def test_montagem_entra_sozinha_e_gera_previa_e_video_final(tmp_path):
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 9, "concluida")

        args = [a for (_, _, a) in motor.chamadas if "--quadros" not in a and "--narracao" not in a]
        assert args[0] == ["--rapido"] and args[1] == []
        assert c.get(f"/api/videos/{video['id']}/video", params={"previa": True}).status_code == 200
        assert c.get(f"/api/videos/{video['id']}/video").status_code == 200


def test_quando_cai_para_a_cpu_o_log_avisa(tmp_path):
    app, *_ = painel_completo(tmp_path, motor=MotorFalso(aviso_cpu=True))
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")

        itens = c.get("/api/fila").json()["itens"]
        montagem = next(i for i in itens if i["etapa"] == "Montagem")
        assert "CPU" in c.get(f"/api/fila/{montagem['id']}/log").text


def test_o_pc_fica_acordado_so_enquanto_a_fila_trabalha(tmp_path):
    app, _, sistema = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")
        time.sleep(1.2)

        pedidos = [p[1] for p in sistema.pedidos if p[0] == "manter_acordado"]
        assert True in pedidos and pedidos[-1] is False


def test_progresso_do_render_chega_pelos_eventos(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")

        eventos = c.get("/api/eventos", params={"depois": 0, "espera": 0}).json()["eventos"]
        progresso = [e["dados"] for e in eventos if e["tipo"] == "progresso"]
        assert {"feito": 60, "total": 60} == {k: progresso[-1][k] for k in ("feito", "total")}
