"""A conferência da voz pega troca de palavra, aceita número e nome transcritos de outro jeito e lê qualquer WAV."""
import copy
from pathlib import Path

import pytest

from tests.servidor.apoio import PROJETO_MAPA, ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_narracao_e_montagem import DINI, ate_a_narracao, confirmar

PROJETO = copy.deepcopy(PROJETO_MAPA)
PROJETO["cenas"][0].update(texto="Pompeu levou 120.000 soldados até a Cilícia.", fala="Pompeu levou cento e vinte mil soldados até a Cilícia.")
PROJETO["cenas"][1].update(texto="O mar ficou livre em 67 a.C.", fala="O mar ficou livre em sessenta e sete antes de Cristo.")


def painel(tmp_path, **motor):
    m = MotorFalso(**motor)
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=PROJETO), motores=m,
                     conferente=ConferenteFalso())
    return app, m


def parte(c, video, cena):
    return next(p for p in c.get(f"/api/videos/{video['id']}/narracao").json()["partes"] if p["cena"] == cena)


@pytest.mark.parametrize("lido_s01, lido_s02", [
    ("Pompeu levou 120 mil soldados até a Silícia.", "O mar ficou livre em 67 antes de Cristo."),
    ("pompeu levou cento e vinte mil soldados ate a cilicia", "o mar ficou livre em 67 a.C."),
])
def test_numero_sigla_e_nome_transcritos_de_outro_jeito_passam(tmp_path, lido_s01, lido_s02):
    app, _ = painel(tmp_path, leituras={"S01": lido_s01, "S02": lido_s02})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "concluida")


@pytest.mark.parametrize("lido, achado", [
    ("O bar ficou livre em sessenta e sete antes de Cristo.", "bar"),
    ("O mar ficou livre em setenta e sete antes de Cristo.", "setenta"),
    ("O mar livre em sessenta e sete antes de Cristo.", "ficou"),
])
def test_palavra_trocada_ou_engolida_vai_para_voce_ouvir(tmp_path, lido, achado):
    app, _ = painel(tmp_path, leituras={"S02": lido})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "esperando_aprovacao")
        assert achado in " ".join(parte(c, video, "S02")["motivos"])


def test_wav_em_ponto_flutuante_e_pico_normalizado_passam(tmp_path):
    app, _ = painel(tmp_path, flutuante=True, pico=1.0)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "concluida")


def test_sem_transcricao_a_parte_vai_para_voce_ouvir(tmp_path):
    app, motor = painel(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        app.state.voicestudio_falso.transcricao_quebrada = True
        confirmar(c, video)

        assert "transcrever" in esperar(c, video, 8, "esperando_aprovacao")["mensagem"]
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == 1  # gerar de novo não resolve transcrição


def test_parte_aprovada_de_ouvido_nao_e_refeita_depois(tmp_path):
    app, _ = painel(tmp_path, leituras={"S02": "O bar ficou livre em sessenta e sete antes de Cristo."})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        parada = esperar(c, video, 8, "esperando_aprovacao")
        s02 = Path(video["pasta"]) / "audio" / "S02.wav"
        antes = s02.stat().st_mtime_ns

        c.post(f"/api/etapas/{parada['id']}/aprovar")
        esperar(c, video, 9, "concluida")
        esperar(c, video, 10, "esperando_aprovacao")  # com a etapa 10 rodando, refazer uma parte é recusado
        r = c.post(f"/api/videos/{video['id']}/narracao/S01/refazer")
        assert r.status_code == 200, r.text
        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)

        assert s02.stat().st_mtime_ns == antes


def test_trocar_a_voz_narra_tudo_de_novo(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 10, "esperando_aprovacao")  # com a etapa 10 rodando, refazer uma parte é recusado
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns

        c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/refazer")
        assert etapa(c, video, 8)["estado"] == "pronta"  # refazer a narração pede a voz de novo
        confirmar(c, video, voz=DINI)
        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)

        assert s01.stat().st_mtime_ns != antes


def test_refazer_parte_vale_tambem_com_a_etapa_parada_para_ouvir(tmp_path):
    app, _ = painel(tmp_path, leituras={"S02": "O bar ficou livre em sessenta e sete antes de Cristo."})
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 8, "esperando_aprovacao")

        assert c.post(f"/api/videos/{video['id']}/narracao/S02/refazer").status_code == 200


def test_audio_cortado_reto_no_limite_e_pego_e_refeito(tmp_path):
    import struct
    import wave
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 10, "esperando_aprovacao")  # com a etapa 10 rodando, refazer uma parte é recusado
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        with wave.open(str(s01), "rb") as w:
            quadros, taxa = w.readframes(w.getnframes()), w.getframerate()
        amostras = struct.unpack(f"<{len(quadros) // 2}h", quadros)
        with wave.open(str(s01), "wb") as w:  # volume alto demais: a onda achata no limite (mesma fala, mesma voz)
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
            w.writeframes(struct.pack(f"<{len(amostras)}h", *(max(-32767, min(32767, a * 8)) for a in amostras)))

        r = c.post(f"/api/videos/{video['id']}/narracao/S02/refazer")  # nova conferência de todas as partes
        assert r.status_code < 300, r.text

        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)
        assert list((Path(video["pasta"]) / "versoes").glob("08-narracao-conferencia-*/S01.wav"))


def test_ordinal_e_centena_no_feminino_passam(tmp_path):
    projeto = copy.deepcopy(PROJETO_MAPA)
    projeto["cenas"][1].update(texto="Na 1ª batalha, 500 pessoas fugiram.", fala="Na 1ª batalha, 500 pessoas fugiram.")
    m = MotorFalso(leituras={"S02": "Na primeira batalha, quinhentas pessoas fugiram."})
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=m,
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 8, "concluida")


def test_pronuncia_do_projeto_e_o_que_a_voz_deve_ler():
    """Short 06 (09/11): o nome que a voz lê errado tem a grafia de pronúncia no "pronuncia" do projeto. A conferência
    compara com o que a voz leu ("Árlis"), não com a legenda ("Arles"); trocar a pronúncia pede a parte de novo."""
    from servidor import conferencia
    cena = {"id": "S01", "texto": "De Arles a Roma, sem parar.", "fala": "De Arles a Roma, sem parar."}
    projeto = {"pronuncia": {"Arles": "Árlis"}, "cenas": [cena]}

    assert conferencia.fala_da_cena(cena, projeto) == "De Árlis a Roma, sem parar."
    assert conferencia.diferencas(conferencia.fala_da_cena(cena, projeto), "De Arlis a Roma, sem parar.")[1] == []
    assert conferencia.fala_da_cena(cena, {"cenas": [cena]}) == "De Arles a Roma, sem parar."  # sem pronúncia, igual


def test_mudar_a_pronuncia_narra_a_parte_de_novo(tmp_path):
    import json as _json
    from servidor import conferencia
    (tmp_path / "audio").mkdir()
    (tmp_path / "audio" / "S01.wav").write_bytes(b"RIFF")
    cena = {"id": "S01", "texto": "De Arles a Roma.", "fala": "De Arles a Roma."}
    projeto = {"voz": {"perfil": "v1"}, "cenas": [cena]}
    conferencia.registrar_audio(tmp_path, projeto)
    assert conferencia.audio_velho(tmp_path, projeto) == []

    assert conferencia.audio_velho(tmp_path, {**projeto, "pronuncia": {"Arles": "Árlis"}}) == ["S01"]
    assert _json.loads((tmp_path / "audio" / "S01.meta.json").read_text(encoding="utf-8"))["fala"] == "De Arles a Roma."
