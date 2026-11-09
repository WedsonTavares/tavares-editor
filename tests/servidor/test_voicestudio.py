"""O adaptador de verdade do VoiceStudio, contra um servidor HTTP de mentira na mesma máquina."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from servidor.voicestudio import VoiceStudioFechado, VoiceStudioLocal, VozNaoEncontrada


def servidor_de_mentira(rotas: dict):
    class Atende(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path not in rotas:
                self.send_response(404)
                self.end_headers()
                return
            corpo, tipo = rotas[self.path]
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.end_headers()
            self.wfile.write(corpo)

        def do_POST(self):
            recebido = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            rotas.setdefault("recebidos", []).append((self.path, recebido))
            if f"POST {self.path}" not in rotas:
                self.send_response(404)
                self.end_headers()
                return
            corpo, tipo = rotas[f"POST {self.path}"]
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.end_headers()
            self.wfile.write(corpo)

    srv = HTTPServer(("127.0.0.1", 0), Atende)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture
def voicestudio():
    rotas = {"/health": (b"{}", "application/json"),
             "/profiles": (json.dumps([{"id": "7de80535", "name": "IA", "language": "pt",
                                        "ref_text": "Era a maior frota portuguesa."}]).encode(), "application/json"),
             "/profiles/7de80535/audio": (b"RIFF....", "audio/wav")}
    srv = servidor_de_mentira(rotas)
    yield VoiceStudioLocal(f"http://127.0.0.1:{srv.server_port}"), rotas
    srv.shutdown()


def test_lista_as_vozes_com_nome_e_idioma(voicestudio):
    vs, _ = voicestudio

    assert vs.vozes() == [{"id": "7de80535", "nome": "IA", "idioma": "pt"}]


def test_amostra_da_voz(voicestudio):
    vs, _ = voicestudio

    assert vs.amostra("7de80535") == (b"RIFF....", "audio/wav")


def test_voz_sem_amostra(voicestudio):
    vs, _ = voicestudio

    with pytest.raises(VozNaoEncontrada):
        vs.amostra("nao-existe")


def test_texto_da_amostra_que_o_voicestudio_passa_ao_modelo(voicestudio):
    vs, _ = voicestudio

    assert vs.texto_da_amostra("7de80535") == "Era a maior frota portuguesa."
    assert vs.texto_da_amostra("nao-existe") == ""


def test_transcreve_a_amostra_da_voz_com_o_tempo_de_cada_palavra(voicestudio):
    vs, rotas = voicestudio
    rotas["POST /v1/audio/transcriptions"] = (json.dumps({
        "text": "Era a maior frota.", "duration": 3.2,
        "words": [{"word": " Era", "start": 0.1, "end": 0.4}, {"word": "frota.", "start": 0.9, "end": 1.4},
                  {"word": " ", "start": 1.4, "end": 1.4}]}).encode(), "application/json")

    assert vs.transcrever_amostra("7de80535") == {"duracao": 3.2, "palavras": [
        {"palavra": "Era", "inicio": 0.1, "fim": 0.4}, {"palavra": "frota.", "inicio": 0.9, "fim": 1.4}]}
    caminho, corpo = rotas["recebidos"][-1]
    assert caminho == "/v1/audio/transcriptions" and b"RIFF...." in corpo
    assert b'name="language"' not in corpo  # a amostra pode ser de outra língua: o transcritor descobre qual


def test_voz_sem_amostra_para_transcrever(voicestudio):
    vs, _ = voicestudio

    with pytest.raises(VozNaoEncontrada):
        vs.transcrever_amostra("nao-existe")


def test_motor_ainda_carregando_conta_como_fechado(voicestudio):
    vs, rotas = voicestudio
    del rotas["/health"]

    with pytest.raises(VoiceStudioFechado):
        vs.vozes()


def test_voicestudio_desligado():
    with pytest.raises(VoiceStudioFechado):
        VoiceStudioLocal("http://127.0.0.1:9").vozes()
