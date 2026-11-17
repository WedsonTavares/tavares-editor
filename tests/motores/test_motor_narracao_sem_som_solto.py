"""O som solto antes da primeira palavra (11/11). No vídeo 01 do Lupa no Mapa, a narração começava com um som que a
transcrição ouviu como "1" (S01, S06) ou "Um" (S04), e a S05 só falava depois de 1,4 s: a voz às vezes solta meio segundo de
som antes de começar. O lote era cortado a partir do zero, e a cena narrada sozinha nem era conferida no começo. Agora o
motor acha, pela transcrição, onde começa a primeira palavra do texto e corta o que vem antes."""
import io
import math
import struct
import wave

import pytest

from tests.motores.conftest import MOTOR_MAPA, rodar
from tests.motores.test_motor_narracao_frase_por_frase import (ENTRE_FRASES, ENTRE_PALAVRAS, PALAVRA, TAXA, VoiceStudioDeMentira,
                                                                 duracao, short_de_quatro_cenas)  # noqa: F401 (a fixture)

pytestmark = pytest.mark.lento


class VozQueSoltaUmSom(VoiceStudioDeMentira):
    """Antes de cada fala, solta um som de 0,14 s que a transcrição ouve como "1.", e só fala 0,36 s depois."""

    def falar(self, texto):
        amostras, palavras, t = [0] * int(TAXA * 0.05), [], 0.05
        amostras += [int(12000 * math.sin(2 * math.pi * 520 * i / TAXA)) for i in range(int(TAXA * 0.14))]
        palavras.append({"word": "1.", "start": 0.05, "end": 0.19})
        amostras += [0] * int(TAXA * 0.36)
        t = 0.55
        for p in texto.split():
            n = int(TAXA * PALAVRA)
            amostras += [int(9000 * math.sin(2 * math.pi * 220 * i / TAXA)) for i in range(n)]
            palavras.append({"word": p, "start": round(t, 3), "end": round(t + PALAVRA, 3)})
            pausa = ENTRE_FRASES if p[-1] in ".!?" else ENTRE_PALAVRAS
            amostras += [0] * int(TAXA * pausa)
            t += PALAVRA + pausa
        amostras += [0] * int(TAXA * 0.2)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(TAXA)
            w.writeframes(struct.pack(f"<{len(amostras)}h", *amostras))
        self.gerados[len(amostras)] = palavras
        return buf.getvalue()


def fala(palavras):
    return palavras * PALAVRA + (palavras - 1) * ENTRE_PALAVRAS


def comeca_com_o_som_solto(wav) -> bool:
    """O começo do WAV tem o tom do som solto (520 Hz) em vez da fala (220 Hz)."""
    with wave.open(str(wav), "rb") as w:
        dados = struct.unpack(f"<{w.getnframes()}h", w.readframes(w.getnframes()))
    trecho = [v for v in dados[: int(TAXA * 0.35)] if abs(v) > 3000]
    cruzamentos = sum(1 for a, b in zip(trecho, trecho[1:]) if (a < 0) != (b < 0))
    return bool(trecho) and cruzamentos / (len(trecho) / TAXA) / 2 > 400


def test_o_som_solto_sai_de_cada_frase(short_de_quatro_cenas, ambiente):
    """17/11: cada frase sai sozinha do VoiceStudio, e cada uma pode vir com o som solto antes da primeira palavra."""
    vs = VozQueSoltaUmSom()
    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    for cena, palavras in (("S01", 5), ("S02", 6), ("S03", 5), ("S04", 6)):
        wav = short_de_quatro_cenas / "audio" / f"{cena}.wav"
        assert not comeca_com_o_som_solto(wav), cena
        assert fala(palavras) - 0.05 <= duracao(wav) <= fala(palavras) + 0.45, cena  # só a fala, com a margem de sempre


def test_o_som_solto_sai_tambem_da_cena_refeita_sozinha(short_de_quatro_cenas, ambiente):
    vs = VozQueSoltaUmSom()
    env = {**ambiente, "TAVARES_VOICESTUDIO": vs.url}
    assert rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], env).returncode == 0
    (short_de_quatro_cenas / "audio" / "S03.wav").unlink()
    (short_de_quatro_cenas / "audio" / "S03.json").unlink(missing_ok=True)

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], env)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    s03 = short_de_quatro_cenas / "audio" / "S03.wav"
    assert vs.pedidos[-1] == "O lago não tem saída."
    assert not comeca_com_o_som_solto(s03)
    assert fala(5) - 0.05 <= duracao(s03) <= fala(5) + 0.45


def test_sem_a_primeira_palavra_entre_as_tres_ouvidas_nao_corta_nada():
    """Se a transcrição não ouviu o começo do texto (o número que virou "28"), o motor não arrisca cortar a fala."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("motor_comeco", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    palavras = [{"word": "28", "start": 0.4, "end": 0.8}, {"word": "anos", "start": 0.8, "end": 1.1},
                {"word": "depois", "start": 1.1, "end": 1.4}]

    assert m.comeco_da_fala("Vinte e oito anos depois", palavras) is None
    assert m.comeco_da_fala("Karl Búxbi levou", [{"word": "1.", "start": 0.0, "end": 0.14},
                                                 {"word": "Carl", "start": 0.5, "end": 1.0}]) == 0.5
    assert m.comeco_da_fala("rumo a Rál", [{"word": "Um", "start": 0.0, "end": 0.14},
                                           {"word": "rumo", "start": 0.2, "end": 0.5}]) == 0.2
    assert m.comeco_da_fala("Primeiro, subiu", [{"word": "Primeiro,", "start": 1.44, "end": 1.8}]) == 1.44
    assert m.comeco_da_fala("E como passar", [{"word": "E", "start": 0.0, "end": 0.76}]) is None
