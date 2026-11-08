"""Conferência da narração: cada parte é transcrita e comparada com o texto; o que sair errado é refeito ou vai para você."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar


def painel(tmp_path, leituras_erradas=None):
    motor = MotorFalso(leituras_erradas=dict(leituras_erradas or {}))
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=motor)
    return app, motor


def test_narracao_boa_passa_na_conferencia_e_segue_para_a_montagem(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "concluida")
        partes = c.get(f"/api/videos/{video['id']}/narracao").json()["partes"]
        assert all(p["conferida"] and p["nota"] >= 90 for p in partes)


def test_parte_lida_errado_e_refeita_sozinha_uma_vez(tmp_path):
    app, motor = painel(tmp_path, {"S02": 1})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "concluida")
        assert list((Path(video["pasta"]) / "versoes").rglob("S02.wav"))  # a leitura errada ficou guardada
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == 2


def test_parte_que_continua_errada_para_a_etapa_para_voce_ouvir(tmp_path):
    app, _ = painel(tmp_path, {"S02": 5})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        parada = esperar(c, video, 8, "esperando_aprovacao")
        assert "S02" in parada["mensagem"]
        s02 = next(p for p in c.get(f"/api/videos/{video['id']}/narracao").json()["partes"] if p["cena"] == "S02")
        assert s02["conferida"] is False and "palavras completamente diferentes" in s02["transcrito"]


def test_aprovar_a_narracao_conferida_de_ouvido_libera_a_montagem(tmp_path):
    app, _ = painel(tmp_path, {"S02": 5})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        parada = esperar(c, video, 8, "esperando_aprovacao")

        c.post(f"/api/etapas/{parada['id']}/aprovar")

        esperar(c, video, 9, "concluida")


def test_audio_mudo_e_pego_pela_conferencia_e_refeito(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        from tests.servidor.apoio import wav_mudo
        wav_mudo(Path(video["pasta"]) / "audio" / "S01.wav", 3)  # já existe: o motor pula, e a conferência pega
        confirmar(c, video)

        esperar(c, video, 8, "concluida")
        assert list((Path(video["pasta"]) / "versoes").rglob("S01.wav"))
