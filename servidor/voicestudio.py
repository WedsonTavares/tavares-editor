"""Conversa com o VoiceStudio pela API local dele (http://127.0.0.1:3900)."""
import json
import urllib.error
import urllib.parse
import urllib.request

URL_PADRAO = "http://127.0.0.1:3900"


class VoiceStudioFechado(Exception):
    """O VoiceStudio não respondeu: fechado ou com o motor ainda carregando."""

    mensagem = 'Abra o VoiceStudio e espere aparecer "Motor pronto".'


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

    def amostra(self, voz_id: str) -> tuple[bytes, str]:
        dados, tipo = self._get(f"/profiles/{urllib.parse.quote(voz_id, safe='')}/audio", timeout=20)
        return dados, tipo or "audio/wav"
