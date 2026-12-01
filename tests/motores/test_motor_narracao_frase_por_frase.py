"""A narração frase por frase (17/11, pedido do Wedson: "separa o roteiro em frases e pausas, e gera frase por frase
isolada e depois junta"). A tarefa 36 narrava até 4 cenas de uma vez e cortava o áudio no silêncio entre elas, mas o
corte caía no silêncio curto de dentro da palavra: no vídeo 10 do Lupa no Mapa, o "das" de "caídas" foi para a cena
seguinte; no vídeo 16, o "pa" de "mapa" e o "to" de "certo", com a pausa errada junto. Agora cada cena sai do VoiceStudio
sozinha, inteira, sem corte; as pausas entre elas são do motor (o tempo entre a última palavra de uma e a primeira da
seguinte)."""
import io
import json
import math
import re
import struct
import threading
import unicodedata
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

TAXA = 24000
PALAVRA, ENTRE_PALAVRAS, ENTRE_FRASES = 0.22, 0.05, 0.45


def _norm(p):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", p.lower()).encode("ascii", "ignore").decode())


class VoiceStudioDeMentira:
    """Fala cada palavra como um tom curto, com pausa maior depois de ponto; transcreve devolvendo os tempos que gerou.
    `erra_a_transcricao` devolve palavras que não batem com o texto (o corte não é seguro). `falha` (o número do pedido de
    fala, o código e o corpo) responde com erro nesse pedido, como o VoiceStudio faz."""

    def __init__(self, erra_a_transcricao=False, falha=None):
        self.pedidos, self.gerados, self.erra, self.falha = [], {}, erra_a_transcricao, falha
        dono = self

        class Atende(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b"{}")

            def do_POST(self):
                corpo = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path == "/v1/audio/speech":
                    texto = json.loads(corpo)["input"]
                    dono.pedidos.append(texto)
                    if dono.falha and len(dono.pedidos) == dono.falha[0]:
                        self.send_response(dono.falha[1]); self.send_header("Content-Type", "application/json")
                        corpo_do_erro = dono.falha[2]  # o texto puro vai como está; o resto, em JSON
                        self.end_headers(); self.wfile.write(corpo_do_erro.encode() if isinstance(corpo_do_erro, str)
                                                             else json.dumps(corpo_do_erro).encode())
                        return
                    resposta, tipo = dono.falar(texto), "audio/wav"
                else:
                    resposta, tipo = json.dumps(dono.transcrever(corpo)).encode(), "application/json"
                self.send_response(200); self.send_header("Content-Type", tipo); self.end_headers()
                self.wfile.write(resposta)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Atende)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_port}"

    def falar(self, texto):
        amostras, palavras, t = [], [], 0.12
        amostras += [0] * int(TAXA * t)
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
        dados = buf.getvalue()
        self.gerados[len(amostras)] = palavras
        return dados

    def transcrever(self, corpo):
        inicio = corpo.find(b"RIFF")
        with wave.open(io.BytesIO(corpo[inicio:]), "rb") as w:
            n = w.getnframes()
        palavras = self.gerados.get(n)
        if palavras is None:  # uma cena já cortada: devolve as palavras pelo tempo, sem precisar bater
            return {"text": "", "words": []}
        if self.erra:
            palavras = [{**p, "word": "zzz"} for p in palavras]
        return {"text": " ".join(p["word"] for p in palavras), "words": palavras}


@pytest.fixture
def short_de_quatro_cenas(tmp_path):
    pasta = tmp_path / "blocos"
    pasta.mkdir()
    cenas = [{"id": f"S0{i}", "texto": t, "fala": t, "camera": [12.5, 41.9, 2.4] if i == 1 else None, "elementos": []}
             for i, t in enumerate(["Como Roma secou um lago?", "Ano quarenta e um, nas montanhas.",
                                    "O lago não tem saída.", "Quando chove, ele engole as lavouras."], 1)]
    for c in cenas:
        if c["camera"] is None:
            del c["camera"]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Blocos", "arquivo_saida": "b.mp4", "voz": VOZ,
                                                    "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    return pasta


def duracao(wav):
    with wave.open(str(wav), "rb") as w:
        return w.getnframes() / w.getframerate()


def test_cada_frase_sai_sozinha_e_inteira(short_de_quatro_cenas, ambiente):
    vs = VoiceStudioDeMentira()
    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert vs.pedidos == ["Como Roma secou um lago?", "Ano quarenta e um, nas montanhas.", "O lago não tem saída.",
                          "Quando chove, ele engole as lavouras."]  # uma síntese por frase, nunca duas juntas
    audio = short_de_quatro_cenas / "audio"
    for cena, palavras in (("S01", 5), ("S02", 6), ("S03", 5), ("S04", 6)):
        fala = palavras * PALAVRA + (palavras - 1) * ENTRE_PALAVRAS
        assert duracao(audio / f"{cena}.wav") >= fala, cena  # a frase inteira: nada foi cortado
    assert not list(audio.glob("_bloco*"))


def test_a_transcricao_errada_nao_corta_nada(short_de_quatro_cenas, ambiente):
    """O bloco dependia da transcrição para achar o corte; a frase sozinha não depende."""
    vs = VoiceStudioDeMentira(erra_a_transcricao=True)
    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert vs.pedidos == ["Como Roma secou um lago?", "Ano quarenta e um, nas montanhas.", "O lago não tem saída.",
                          "Quando chove, ele engole as lavouras."]
    assert all((short_de_quatro_cenas / "audio" / f"S0{i}.wav").exists() for i in range(1, 5))


def test_refazer_uma_parte_narra_so_ela(short_de_quatro_cenas, ambiente):
    vs = VoiceStudioDeMentira()
    env = {**ambiente, "TAVARES_VOICESTUDIO": vs.url}
    assert rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], env).returncode == 0
    (short_de_quatro_cenas / "audio" / "S03.wav").unlink()
    (short_de_quatro_cenas / "audio" / "S03.json").unlink()

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], env)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert vs.pedidos[-1] == "O lago não tem saída."


def _linha_do_erro(saida):
    return next(linha for linha in saida.splitlines() if "ERRO:" in linha)


def test_o_motor_da_voz_que_cai_ao_carregar_vem_com_o_que_fazer(short_de_quatro_cenas, ambiente):
    """01/12 (o vídeo 19 do Lupa no Mapa, a voz nova no VoxCPM2): o painel só mostrava "HTTPError: HTTP Error 500". O
    VoiceStudio guarda uma cópia do motor para a tela dele e outra para a API; com a da tela ainda carregada (ela fica 5
    minutos depois da última geração), a do painel não coube na memória e caiu ao carregar."""
    queda = {"error": {"message": "voxcpm2 sidecar closed pipe mid-generate. Last stderr: …h: ~\\AppData\\Local\\OmniVoice"
                                  " | Loading model from safetensors: model.safetensors", "type": "server_error"}}
    vs = VoiceStudioDeMentira(falha=(2, 500, queda))

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode != 0
    erro = _linha_do_erro(r.stdout)
    assert "S02" in erro and "motor da voz" in erro and "5 minutos" in erro and "Tentar de novo" in erro, erro
    assert "voxcpm2 sidecar closed pipe mid-generate" in erro, erro  # o motivo dele aparece, sem o fim do log
    assert "HTTPError" not in erro and "Last stderr" not in erro, erro
    assert (short_de_quatro_cenas / "audio" / "S01.wav").exists()  # a frase narrada antes fica
    assert not (short_de_quatro_cenas / "audio" / "S02.wav").exists()


def test_outro_erro_do_voicestudio_mostra_o_motivo_dele(short_de_quatro_cenas, ambiente):
    vs = VoiceStudioDeMentira(falha=(1, 404, {"detail": "Voice profile not found"}))

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode != 0
    erro = _linha_do_erro(r.stdout)
    assert "S01" in erro and "404" in erro and "Voice profile not found" in erro, erro
    assert "5 minutos" not in erro, erro


def test_a_resposta_em_texto_puro_tambem_aparece(short_de_quatro_cenas, ambiente):
    vs = VoiceStudioDeMentira(falha=(1, 500, "Engine crashed: CUDA error"))

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode != 0
    assert "Engine crashed: CUDA error" in _linha_do_erro(r.stdout)


def test_pronuncia_vale_so_para_a_voz(short_de_quatro_cenas, ambiente):
    """Short 06 (09/11): para a voz ler "Árlis", a grafia de pronúncia foi parar no roteiro e na legenda ("ÁRLIS"). Agora
    ela fica no "pronuncia" do projeto: a voz lê assim, e o texto e a legenda continuam com o nome certo."""
    arquivo = short_de_quatro_cenas / "projeto.json"
    projeto = json.loads(arquivo.read_text(encoding="utf-8"))
    projeto["pronuncia"] = {"Roma": "Rôma", "lavouras": "lavôras"}
    arquivo.write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    vs = VoiceStudioDeMentira()

    r = rodar(MOTOR_MAPA, [short_de_quatro_cenas, "--narracao"], {**ambiente, "TAVARES_VOICESTUDIO": vs.url})

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert vs.pedidos == ["Como Rôma secou um lago?", "Ano quarenta e um, nas montanhas.", "O lago não tem saída.",
                          "Quando chove, ele engole as lavôras."]
    assert all((short_de_quatro_cenas / "audio" / f"S0{i}.wav").exists() for i in range(1, 5))
    assert json.loads(arquivo.read_text(encoding="utf-8"))["cenas"][0]["texto"] == "Como Roma secou um lago?"
