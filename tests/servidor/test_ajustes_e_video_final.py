"""Ajustes e vídeo final: conferência do vídeo, pedido de ajuste com remontagem e a aprovação final."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar


def ate_o_video_final(c, tmp_path):
    video = ate_a_narracao(c, tmp_path)
    confirmar(c, video)
    return video


def painel(tmp_path, cenarios=("escreve", "projeto"), problemas=()):
    motor, conferente = MotorFalso(), ConferenteFalso(problemas=list(problemas))
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=list(cenarios)), motores=motor, conferente=conferente)
    return app, motor, conferente


def test_depois_da_montagem_o_video_e_conferido_e_espera_a_aprovacao_final(tmp_path):
    app, _, conferente = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

        esperar(c, video, 10, "esperando_aprovacao")
        relatorio = c.get(f"/api/videos/{video['id']}/conferencia-video").json()
        assert relatorio["ok"] is True and conferente.chamadas[0][1] == "vertical"


def test_problema_na_conferencia_aparece_para_voce(tmp_path):
    app, *_ = painel(tmp_path, problemas=["Volume"])
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

        parada = esperar(c, video, 10, "esperando_aprovacao")
        assert "Volume" in parada["mensagem"]
        assert c.get(f"/api/videos/{video['id']}/conferencia-video").json()["ok"] is False


def test_aprovar_o_video_final_libera_o_pacote(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")

        assert etapa(c, video, 10)["estado"] == "concluida"
        assert etapa(c, video, 11)["estado"] != "bloqueada"


def test_pedido_de_ajuste_renarra_so_o_que_mudou_e_remonta_guardando_a_versao(tmp_path):
    app, motor, _ = painel(tmp_path, cenarios=("escreve", "projeto", "ajuste"))
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns
        narracoes = sum("--narracao" in a for (_, _, a) in motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Troque 3 meses por noventa dias na S02."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert s01.stat().st_mtime_ns == antes
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == narracoes + 1
        versoes = Path(video["pasta"]) / "versoes"
        assert list(versoes.rglob("S02.wav")) and list(versoes.rglob("*.mp4"))


def test_ajuste_so_visual_nao_mexe_na_narracao(tmp_path):
    app, motor, _ = painel(tmp_path, cenarios=("escreve", "projeto", "ajuste_visual"))
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        narracoes = sum("--narracao" in a for (_, _, a) in motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Câmera mais perto no começo."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == narracoes


def test_player_pode_avancar_e_voltar(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        esperar(c, video, 10, "esperando_aprovacao")

        r = c.get(f"/api/videos/{video['id']}/video", headers={"Range": "bytes=0-3"})

        assert r.status_code == 206 and len(r.content) == 4
