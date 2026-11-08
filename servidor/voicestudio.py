"""Conversa com o VoiceStudio pela API local dele (http://127.0.0.1:3900)."""
import json
import urllib.error
import urllib.parse
import urllib.request

URL_PADRAO = "http://127.0.0.1:3900"


class VoiceStudioFechado(Exception):
    """O VoiceStudio não respondeu: fechado ou com o motor ainda carregando."""

    mensagem = 'Abra o VoiceStudio e espere aparecer "Motor pronto".'


class VoiceStudioDemorou(VoiceStudioFechado):
    """O VoiceStudio está aberto, mas a transcrição passou do tempo (um áudio muito longo, por exemplo)."""

    mensagem = "O VoiceStudio passou de uma hora transcrevendo e não terminou. Divida a gravação em partes menores."


class VozNaoEncontrada(LookupError):
    pass


class VoiceStudioLocal:
    def __init__(self, url: str = URL_PADRAO):
        self.url = url
        self._abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # nunca passa por proxy

    def _get(self, caminho: str, timeout: float) -> tuple[bytes, str]:
        try:
            with self._abridor.open(self.url + caminho, timeout=timeout) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise VozNaoEncontrada(caminho) from e
            raise VoiceStudioFechado() from e
        except (urllib.error.URLError, OSError) as e:
            raise VoiceStudioFechado() from e

    def vozes(self) -> list[dict]:
        try:
            self._get("/health", timeout=5)  # o mesmo que os motores conferem antes de narrar
            dados, _ = self._get("/profiles", timeout=5)
        except VozNaoEncontrada as e:
            raise VoiceStudioFechado() from e
        return [{"id": v["id"], "nome": v.get("name") or v["id"], "idioma": v.get("language")}
                for v in json.loads(dados)]

    def transcrever_palavras(self, arquivo) -> dict:
        """A transcrição com o tempo de cada palavra (tarefa 20: as falas do meu material, para a decupagem).
        Devolve {"texto": ..., "palavras": [{"palavra", "inicio", "fim"}]}."""
        import uuid
        limite = uuid.uuid4().hex
        partes = []
        for nome, valor in (("model", "whisper-1"), ("language", "pt"), ("response_format", "verbose_json"),
                            ("timestamp_granularities[]", "word"), ("timestamp_granularities[]", "segment")):
            partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode())
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="material.wav"\r\n'
                      "Content-Type: audio/wav\r\n\r\n".encode() + arquivo.read_bytes() + b"\r\n")
        partes.append(f"--{limite}--\r\n".encode())
        pedido = urllib.request.Request(self.url + "/v1/audio/transcriptions", data=b"".join(partes),
                                        headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
        try:
            with self._abridor.open(pedido, timeout=3600) as r:
                bruto = json.loads(r.read().decode("utf-8"))
        except TimeoutError as e:
            raise VoiceStudioDemorou() from e
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise VoiceStudioFechado() from e
        palavras = [{"palavra": (w.get("word") or "").strip(), "inicio": float(w.get("start", 0)), "fim": float(w.get("end", 0))}
                    for w in bruto.get("words") or [] if (w.get("word") or "").strip()]
        return {"texto": bruto.get("text", ""), "palavras": palavras}

    def transcrever(self, arquivo) -> str:
        """Transcreve o áudio sem receber o texto esperado: é a conferência da narração (a voz leu o que devia?)."""
        import uuid
        limite = uuid.uuid4().hex
        partes = []
        for nome, valor in (("model", "whisper-1"), ("language", "pt"), ("response_format", "json")):
            partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode())
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="parte.wav"\r\n'
                      "Content-Type: audio/wav\r\n\r\n".encode() + arquivo.read_bytes() + b"\r\n")
        partes.append(f"--{limite}--\r\n".encode())
        pedido = urllib.request.Request(self.url + "/v1/audio/transcriptions", data=b"".join(partes),
                                        headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
        try:
            with self._abridor.open(pedido, timeout=300) as r:
                return json.loads(r.read().decode("utf-8")).get("text", "")
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise VoiceStudioFechado() from e

    def amostra(self, voz_id: str) -> tuple[bytes, str]:
        dados, tipo = self._get(f"/profiles/{urllib.parse.quote(voz_id, safe='')}/audio", timeout=20)
        return dados, tipo or "audio/wav"
