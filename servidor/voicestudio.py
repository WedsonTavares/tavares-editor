"""Conversa com o VoiceStudio pela API local dele (http://127.0.0.1:3900)."""
import json
import urllib.error
import urllib.parse
import urllib.request

URL_PADRAO = "http://127.0.0.1:3900"
# A Fábrica narra em português do Brasil (o VoiceStudio entende "pt" como pt-BR). O idioma do perfil não decide: o "IA"
# estava marcado como English, e o Short 02 saiu narrado assim.
IDIOMA_DA_NARRACAO = "pt"
EXTENSOES = {"audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav", "audio/x-wav": "wav", "audio/flac": "flac",
             "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/aac": "aac", "audio/webm": "webm"}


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

    def _transcrever_com_tempos(self, dados: bytes, nome: str, tipo: str, timeout: float,
                                idioma: str | None = "pt") -> tuple[dict, list[dict]]:
        """A transcrição crua e as palavras com o tempo de cada uma ([{"palavra", "inicio", "fim"}]).
        Sem idioma, o transcritor descobre sozinho."""
        import uuid
        limite = uuid.uuid4().hex
        partes = []
        campos = [("model", "whisper-1"), ("response_format", "verbose_json"),
                  ("timestamp_granularities[]", "word"), ("timestamp_granularities[]", "segment")]
        if idioma:
            campos.insert(1, ("language", idioma))
        for campo, valor in campos:
            partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{campo}"\r\n\r\n{valor}\r\n'.encode())
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="{nome}"\r\n'
                      f"Content-Type: {tipo}\r\n\r\n".encode() + dados + b"\r\n")
        partes.append(f"--{limite}--\r\n".encode())
        pedido = urllib.request.Request(self.url + "/v1/audio/transcriptions", data=b"".join(partes),
                                        headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
        try:
            with self._abridor.open(pedido, timeout=timeout) as r:
                bruto = json.loads(r.read().decode("utf-8"))
        except TimeoutError as e:
            raise VoiceStudioDemorou() from e
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise VoiceStudioFechado() from e
        palavras = [{"palavra": (w.get("word") or "").strip(), "inicio": float(w.get("start", 0)), "fim": float(w.get("end", 0))}
                    for w in bruto.get("words") or [] if (w.get("word") or "").strip()]
        return bruto, palavras

    def transcrever_palavras(self, arquivo, idioma: str = IDIOMA_DA_NARRACAO) -> dict:
        """A transcrição com o tempo de cada palavra (tarefa 20: as falas do meu material, para a decupagem).
        Devolve {"texto": ..., "palavras": [{"palavra", "inicio", "fim"}]}. O idioma é o português de sempre; a versão em
        inglês (tarefa 119) transcreve a narração dela em inglês."""
        bruto, palavras = self._transcrever_com_tempos(arquivo.read_bytes(), "material.wav", "audio/wav", timeout=3600,
                                                       idioma=idioma)
        return {"texto": bruto.get("text", ""), "palavras": palavras}

    def sintetizar(self, voz_id: str, texto: str, idioma: str) -> bytes:
        """Tarefa 119: a fala narrada pela voz do perfil, no idioma pedido (a versão em inglês), em WAV. O mesmo pedido que
        o motor do mapa faz (o modelo, a velocidade e os passos de sempre)."""
        corpo = json.dumps({"model": "omnivoice", "input": texto, "voice": voz_id, "response_format": "wav", "language": idioma,
                            "speed": 1.0, "num_step": 32}).encode("utf-8")
        pedido = urllib.request.Request(self.url + "/v1/audio/speech", data=corpo, headers={"Content-Type": "application/json"})
        try:
            with self._abridor.open(pedido, timeout=600) as r:
                return r.read()
        except (urllib.error.URLError, OSError) as e:  # fechado, com o motor carregando, ou passou de 10 minutos
            raise VoiceStudioFechado() from e

    def texto_da_amostra(self, voz_id: str) -> str:
        """O texto que o VoiceStudio passa ao modelo como "o que a amostra fala" (o ref_text do perfil); "" sem texto."""
        try:
            dados, _ = self._get("/profiles", timeout=5)
        except VozNaoEncontrada as e:
            raise VoiceStudioFechado() from e
        return next((v.get("ref_text") or "" for v in json.loads(dados) if v["id"] == voz_id), "")

    def transcrever_amostra(self, voz_id: str) -> dict:
        """A amostra da voz transcrita, com o tempo de cada palavra: {"duracao", "palavras"}. Sem amostra: VozNaoEncontrada.
        O idioma fica com o transcritor: a amostra pode ser de outra língua, e forçar o português a desfigura."""
        dados, tipo = self.amostra(voz_id)
        tipo = tipo.split(";")[0].strip().lower()
        bruto, palavras = self._transcrever_com_tempos(dados, f"amostra.{EXTENSOES.get(tipo, 'wav')}", tipo or "audio/wav",
                                                       timeout=300, idioma=None)
        return {"duracao": float(bruto.get("duration") or 0), "palavras": palavras}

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
