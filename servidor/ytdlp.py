"""O yt-dlp, para a busca interna do YouTube ("Shorts deste mês") e as abas dos canais, sem gastar cota (decisões Q7 e Q17),
e para a legenda do vídeo original do canal modelo, que o roteiro segue (tarefa 28).

Só lê listas (--flat-playlist -J) e legendas (--skip-download): não baixa vídeo nenhum. Espera um pouco entre as chamadas, para o YouTube não pedir o
"confirme que não é um robô". O que o yt-dlp devolve muda com o YouTube, então quem lê a saída aceita campos faltando.
"""
import json
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from servidor.processos import GRUPO_PROPRIO, encerrar_arvore, juntar
from servidor.programas import SEM_JANELA

PAUSA_S = 1.5


class YtdlpFalhou(Exception):
    pass


class YtdlpParado(YtdlpFalhou):
    """O painel está fechando: nada de yt-dlp novo."""


class YtdlpDeVerdade:
    def __init__(self, executavel: str | None = None):
        self.executavel = executavel
        self._proc: subprocess.Popen | None = None
        self._ultima = 0.0
        self._trava = threading.Lock()
        self._parado = False

    def _rodar(self, argumentos: list[str], exige_saida: bool = True) -> str:
        if self._parado:
            raise YtdlpParado("O painel está fechando.")
        exe = self.executavel or shutil.which("yt-dlp")
        if not exe:
            raise YtdlpFalhou("O yt-dlp não está instalado. Abra Configurações > Programas e instale.")
        with self._trava:
            espera = PAUSA_S - (time.monotonic() - self._ultima)
            if espera > 0:
                time.sleep(espera)
            try:
                proc = self._proc = subprocess.Popen(
                    [exe, "--no-warnings", *argumentos],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                    **juntar(GRUPO_PROPRIO, SEM_JANELA))
                saida, erro = proc.communicate(timeout=120)
            except subprocess.TimeoutExpired:
                encerrar_arvore(proc)
                raise YtdlpFalhou("O yt-dlp demorou demais para ler o YouTube.") from None
            except OSError as e:
                raise YtdlpFalhou(f"Não consegui rodar o yt-dlp: {e}") from None
            finally:
                self._proc = None
                self._ultima = time.monotonic()
        if proc.returncode != 0 or (exige_saida and not saida.strip()):
            ultima = next((l for l in reversed(erro.splitlines()) if l.strip()), "")
            raise YtdlpFalhou(f"O yt-dlp não conseguiu ler o YouTube ({ultima[:160]}). Se continuar, atualize o yt-dlp "
                              "em Configurações > Programas.")
        return saida

    def json(self, url: str, limite: int) -> dict:
        saida = self._rodar(["--flat-playlist", "-J", "--playlist-end", str(limite), url])
        try:
            return json.loads(saida)
        except ValueError:
            raise YtdlpFalhou("O yt-dlp devolveu uma resposta que não deu para ler.") from None

    def legenda(self, url: str) -> str | None:
        """A legenda em inglês do vídeo (a enviada pelo canal ou a automática), como WebVTT. Não baixa o vídeo.
        Se o yt-dlp sair com erro (um 429 numa das legendas, por exemplo) mas a legenda tiver chegado, ela vale."""
        with tempfile.TemporaryDirectory() as pasta:
            erro = None
            try:
                self._rodar(["--skip-download", "--ignore-no-formats-error", "--write-subs", "--write-auto-subs",
                             "--sub-langs", "en-orig,en", "--sub-format", "vtt", "-o", str(Path(pasta) / "%(id)s.%(ext)s"), url],
                            exige_saida=False)
            except YtdlpParado:
                raise
            except YtdlpFalhou as e:
                erro = e
            arquivos = sorted(Path(pasta).glob("*.vtt"), key=lambda a: a.name)  # .en-orig (a fala original) vem antes de .en
            if arquivos:
                return arquivos[0].read_text(encoding="utf-8", errors="replace")
            if erro:
                raise erro
            return None

    def parar(self) -> None:
        """Só ao fechar o painel: o que está rodando para agora e nada novo começa."""
        self._parado = True
        proc = self._proc
        if proc is not None:
            encerrar_arvore(proc)


def entradas(saida: dict) -> list[dict]:
    """Os vídeos de uma lista do yt-dlp: código, título, canal (quando vem) e views (quando vem)."""
    videos = []
    for e in saida.get("entries") or []:
        if not isinstance(e, dict) or not e.get("id"):
            continue
        videos.append({"id": e["id"], "titulo": e.get("title") or "", "canal_id": e.get("channel_id"),
                       "canal": e.get("channel") or e.get("uploader"), "views": e.get("view_count"),
                       "duracao": e.get("duration")})
    return videos


def url_da_busca(termo: str, filtro: str) -> str:
    from urllib.parse import quote_plus
    return f"https://www.youtube.com/results?search_query={quote_plus(termo)}&sp={filtro}"


def url_da_aba(canal_id: str, aba: str) -> str:
    return f"https://www.youtube.com/channel/{canal_id}/{aba}"

