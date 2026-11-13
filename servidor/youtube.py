"""YouTube Data API v3 (decisões Q7, Q17 e Q26): a chave de cada perfil, a cota do dia e os números públicos.

A chave fica na pasta de dados do perfil (fora do repositório e do estúdio) e só sai daqui mascarada. A cota é de
10.000 unidades por dia e zera à meia-noite do Pacífico, como no Google: ler vídeos, canais e listas custa 1; buscar, 100.
Views, curtidas e comentários são públicos: uma chave lê qualquer canal. Retenção e taxa de cliques não: só no Studio.
"""
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://www.googleapis.com/youtube/v3/"
PACIFICO = ZoneInfo("America/Los_Angeles")
LIMITE_DO_DIA = 10_000
CUSTO = {"videos": 1, "channels": 1, "playlistItems": 1, "search": 100}
FORMATO_DA_CHAVE = re.compile(r"^AIza[0-9A-Za-z_-]{35}$")
ID_DE_VIDEO = re.compile(r"^[A-Za-z0-9_-]{11}$")
ID_DE_CANAL = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
PAGINAS_DE_ENVIOS = 4  # até 200 vídeos por canal numa atualização
HASHTAG = re.compile(r"#\w+")  # tarefa 84: as hashtags do título e da descrição (com acento)
_TRAVA_DA_COTA = threading.Lock()  # dois cliques ao mesmo tempo não perdem unidade no contador


class ErroDoYouTube(Exception):
    """Base: a mensagem já está em português, pronta para a tela."""
    status = 502


class SemChave(ErroDoYouTube):
    status = 409

    def __init__(self):
        super().__init__("Cadastre a chave do YouTube do seu perfil (o guia mostra como criar, de graça).")


class ChaveRecusada(ErroDoYouTube):
    status = 400

    def __init__(self):
        super().__init__("O Google recusou a chave. Confira se copiou inteira e se a YouTube Data API v3 está ativada no projeto.")


class CotaDoDia(ErroDoYouTube):
    status = 429

    def __init__(self, zera_em: datetime):
        super().__init__(f"A cota de hoje do YouTube acabou neste perfil. Ela zera {_quando(zera_em)}.")


class CotaDoGoogle(ErroDoYouTube):
    status = 429

    def __init__(self):
        super().__init__("O Google diz que a cota de hoje desta chave acabou. Ela zera à meia-noite do Pacífico.")


class NaoAchado(ErroDoYouTube):
    status = 404


class SemConexao(ErroDoYouTube):
    def __init__(self):
        super().__init__("Não consegui falar com o YouTube (sem internet?). Tente de novo daqui a pouco.")


class ErroDoGoogle(Exception):
    """A resposta de erro do Google, com o corpo JSON dela."""

    def __init__(self, status: int, corpo: dict):
        super().__init__(f"Google respondeu {status}")
        self.status, self.corpo = status, corpo

    @property
    def motivos(self) -> set[str]:
        erro = self.corpo.get("error") or {}
        motivos = {e.get("reason", "") for e in erro.get("errors", [])}
        motivos |= {d.get("reason", "") for d in erro.get("details", [])}
        return motivos


class GoogleHTTP:
    """O Google de verdade. Nunca põe a chave em mensagem de erro."""

    def get_json(self, caminho: str, params: dict) -> dict:
        url = API + caminho + "?" + urllib.parse.urlencode(params)
        erro: Exception
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                corpo = json.loads(e.read().decode("utf-8"))
            except ValueError:
                corpo = {}
            erro = ErroDoGoogle(e.code, corpo)
        except (urllib.error.URLError, OSError, ValueError):
            erro = SemConexao()
        raise erro  # fora do except: a exceção não leva junto a original, cuja URL tem a chave


def _quando(momento: datetime) -> str:
    local = momento.astimezone()
    hoje = datetime.now().astimezone().date()
    return f"às {local:%H:%M}" if local.date() == hoje else f"amanhã às {local:%H:%M}" if local.date() == hoje + timedelta(days=1) \
        else f"em {local:%d/%m} às {local:%H:%M}"


def id_do_video(link: str) -> str | None:
    """Shorts, watch?v=, youtu.be, Studio ou só o código de 11 letras."""
    link = link.strip()
    if ID_DE_VIDEO.match(link):
        return link
    try:
        url = urllib.parse.urlparse(link if "://" in link else "https://" + link)
    except ValueError:
        return None
    host = (url.hostname or "").removeprefix("www.").removeprefix("m.")
    partes = [p for p in url.path.split("/") if p]
    candidato = None
    if host == "youtu.be" and partes:
        candidato = partes[0]
    elif host in ("youtube.com", "studio.youtube.com", "music.youtube.com"):
        if url.path == "/watch":
            candidato = urllib.parse.parse_qs(url.query).get("v", [None])[0]
        elif len(partes) >= 2 and partes[0] in ("shorts", "video", "live", "embed"):
            candidato = partes[1]
    return candidato if candidato and ID_DE_VIDEO.match(candidato) else None


def canal_do_link(link: str) -> dict | None:
    """@nome, youtube.com/@nome ou youtube.com/channel/UC...: o que a API aceita para achar o canal."""
    link = link.strip()
    if link.startswith("@"):
        return {"forHandle": link}
    if ID_DE_CANAL.match(link):
        return {"id": link}
    try:
        url = urllib.parse.urlparse(link if "://" in link else "https://" + link)
    except ValueError:
        return None
    if (url.hostname or "").removeprefix("www.").removeprefix("m.") != "youtube.com":
        return None
    partes = [p for p in url.path.split("/") if p]
    if partes and partes[0].startswith("@"):
        return {"forHandle": partes[0]}
    if len(partes) >= 2 and partes[0] == "channel" and ID_DE_CANAL.match(partes[1]):
        return {"id": partes[1]}
    return None


def _rfc3339(momento: datetime) -> str:
    """O formato de data que a API pede, sempre em UTC."""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def segundos(duracao_iso: str | None) -> int | None:
    """PT1M3S vira 63; PT12M vira 720."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duracao_iso or "")
    if not m:
        return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + se


def _numero(estatisticas: dict, campo: str) -> int | None:
    valor = estatisticas.get(campo)
    return int(valor) if valor is not None else None  # curtidas ocultas ou comentários desligados: sem número


class ContaDoYouTube:
    """A chave e a cota de um perfil. `pasta` é a pasta de dados do perfil."""

    def __init__(self, pasta: Path, google):
        self.pasta, self.google = pasta, google

    @classmethod
    def do_perfil(cls, pasta_dados: Path, perfil_id: int, google) -> "ContaDoYouTube":
        """A chave e a cota ficam em <dados>/perfis/<id>: um perfil não vê a chave do outro."""
        return cls(pasta_dados / "perfis" / str(perfil_id), google)

    # --- chave ---------------------------------------------------------------------------------------------
    @property
    def _arquivo_da_chave(self) -> Path:
        return self.pasta / "youtube.json"

    def chave(self) -> str | None:
        try:
            return json.loads(self._arquivo_da_chave.read_text(encoding="utf-8")).get("chave")
        except (OSError, ValueError):
            return None

    def mascarada(self) -> str | None:
        chave = self.chave()
        return f"{chave[:4]}…{chave[-4:]}" if chave else None

    def guardar(self, chave: str) -> None:
        """Confere com o Google (1 unidade) antes de guardar: chave errada nem entra. Trocar a chave vale mesmo com a
        cota do dia no fim, e "cota do Google esgotada" também prova que a chave é boa."""
        try:
            self._chamar("videos", {"part": "id", "id": "jNQXAC9IVRw"}, chave=chave, respeitar_cota=False)
        except CotaDoGoogle:
            pass
        self.pasta.mkdir(parents=True, exist_ok=True)
        self._arquivo_da_chave.write_text(json.dumps({"chave": chave}), encoding="utf-8")

    def apagar(self) -> None:
        self._arquivo_da_chave.unlink(missing_ok=True)

    # --- cota ----------------------------------------------------------------------------------------------
    @property
    def _arquivo_da_cota(self) -> Path:
        return self.pasta / "cota.json"

    @staticmethod
    def _hoje_no_pacifico() -> str:
        return datetime.now(PACIFICO).date().isoformat()

    @staticmethod
    def zera_em() -> datetime:
        amanha = datetime.now(PACIFICO).date() + timedelta(days=1)
        return datetime(amanha.year, amanha.month, amanha.day, tzinfo=PACIFICO)

    def usado(self) -> int:
        try:
            dados = json.loads(self._arquivo_da_cota.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return 0
        return int(dados.get("usado", 0)) if dados.get("dia") == self._hoje_no_pacifico() else 0

    def cota(self) -> dict:
        return {"usado": self.usado(), "limite": LIMITE_DO_DIA, "zera_em": self.zera_em().astimezone().isoformat(timespec="minutes")}

    def _gastar(self, unidades: int, respeitar_cota: bool = True) -> None:
        with _TRAVA_DA_COTA:
            usado = self.usado()
            if respeitar_cota and usado + unidades > LIMITE_DO_DIA:
                raise CotaDoDia(self.zera_em())
            self.pasta.mkdir(parents=True, exist_ok=True)
            self._arquivo_da_cota.write_text(json.dumps({"dia": self._hoje_no_pacifico(), "usado": usado + unidades}),
                                             encoding="utf-8")

    # --- chamadas ------------------------------------------------------------------------------------------
    def _chamar(self, caminho: str, params: dict, chave: str | None = None, respeitar_cota: bool = True) -> dict:
        chave = chave or self.chave()
        if not chave:
            raise SemChave()
        self._gastar(CUSTO[caminho], respeitar_cota)  # o Google conta a chamada mesmo quando ela dá erro
        try:
            return self.google.get_json(caminho, {**params, "key": chave})
        except ErroDoGoogle as e:
            status, motivos = e.status, e.motivos
        if motivos & {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"}:
            raise CotaDoGoogle()
        if status == 400 or motivos & {"keyInvalid", "API_KEY_INVALID", "accessNotConfigured", "SERVICE_DISABLED"}:
            raise ChaveRecusada()
        raise ErroDoYouTube(f"O YouTube respondeu com erro ({status}). Tente de novo daqui a pouco.")

    def numeros(self, ids: list[str]) -> dict[str, dict]:
        """Views, curtidas, comentários, canal e duração de até 50 vídeos por unidade de cota."""
        resultado = {}
        for i in range(0, len(ids), 50):
            dados = self._chamar("videos", {"part": "statistics,snippet,contentDetails", "id": ",".join(ids[i:i + 50]),
                                            "maxResults": 50})
            for item in dados.get("items", []):
                est, snippet = item.get("statistics", {}), item.get("snippet", {})
                resultado[item["id"]] = {
                    "titulo": snippet.get("title", ""), "publicado_em": snippet.get("publishedAt"),
                    "canal_id": snippet.get("channelId"), "canal": snippet.get("channelTitle"),
                    "duracao_s": segundos(item.get("contentDetails", {}).get("duration")),
                    "visualizacoes": _numero(est, "viewCount"), "curtidas": _numero(est, "likeCount"),
                    "comentarios": _numero(est, "commentCount")}
        return resultado

    def detalhes(self, ids: list[str]) -> dict[str, dict]:
        """Tarefa 84 (a busca do dia): o mesmo que `numeros`, mais as tags do vídeo e as hashtags do título e da
        descrição. Também 1 unidade a cada 50 vídeos."""
        resultado = {}
        for i in range(0, len(ids), 50):
            dados = self._chamar("videos", {"part": "statistics,snippet,contentDetails", "id": ",".join(ids[i:i + 50]),
                                            "maxResults": 50})
            for item in dados.get("items", []):
                est, snippet = item.get("statistics", {}), item.get("snippet", {})
                texto = f"{snippet.get('title', '')}\n{snippet.get('description', '')}"
                resultado[item["id"]] = {
                    "titulo": snippet.get("title", ""), "publicado_em": snippet.get("publishedAt"),
                    "canal_id": snippet.get("channelId"), "canal": snippet.get("channelTitle"),
                    "duracao_s": segundos(item.get("contentDetails", {}).get("duration")),
                    "visualizacoes": _numero(est, "viewCount"), "curtidas": _numero(est, "likeCount"),
                    "comentarios": _numero(est, "commentCount"), "tags": [str(t) for t in snippet.get("tags") or []],
                    "hashtags": sorted({h.lower() for h in HASHTAG.findall(texto)})}
        return resultado

    def buscar(self, termo: str, desde: datetime, duracao: str | None = None, idioma: str | None = None,
               regiao: str | None = None) -> list[dict]:
        """Os vídeos mais vistos publicados desde a data (100 unidades de cota por busca)."""
        params = {"part": "snippet", "q": termo, "type": "video", "order": "viewCount", "maxResults": 50,
                  "publishedAfter": _rfc3339(desde)}
        if duracao:
            params["videoDuration"] = duracao
        if idioma:
            params["relevanceLanguage"] = idioma
        if regiao:
            params["regionCode"] = regiao
        dados = self._chamar("search", params)
        return [{"id": i["id"]["videoId"], "canal_id": i["snippet"]["channelId"], "canal": i["snippet"].get("channelTitle"),
                 "titulo": i["snippet"].get("title", "")} for i in dados.get("items", []) if i.get("id", {}).get("videoId")]

    def canais(self, ids: list[str]) -> dict[str, dict]:
        """Data de criação, inscritos, views e a lista de envios de até 50 canais por unidade de cota."""
        resultado = {}
        for i in range(0, len(ids), 50):
            dados = self._chamar("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50]),
                                              "maxResults": 50})
            for item in dados.get("items", []):
                est = item.get("statistics", {})
                resultado[item["id"]] = {
                    "nome": item.get("snippet", {}).get("title", ""), "criado_em": item.get("snippet", {}).get("publishedAt"),
                    "pais": item.get("snippet", {}).get("country"), "inscritos": _numero(est, "subscriberCount"),
                    "views": _numero(est, "viewCount"), "videos": _numero(est, "videoCount"),
                    "uploads": item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")}
        return resultado

    def canal(self, link: str) -> dict:
        parametro = canal_do_link(link)
        if parametro is None:
            raise NaoAchado("Não reconheci esse link de canal. Use o endereço do canal, como youtube.com/@seucanal.")
        dados = self._chamar("channels", {"part": "snippet,contentDetails", **parametro})
        if not dados.get("items"):
            raise NaoAchado("O YouTube não achou esse canal. Confira o @ do canal.")
        item = dados["items"][0]
        return {"id": item["id"], "titulo": item["snippet"]["title"],
                "uploads": item["contentDetails"]["relatedPlaylists"]["uploads"]}

    def envios(self, uploads: str, paginas: int = PAGINAS_DE_ENVIOS) -> list[dict]:
        """Os vídeos publicados no canal, do mais novo para o mais antigo (1 unidade a cada 50)."""
        videos, pagina = [], None
        for _ in range(paginas):
            params = {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": 50}
            if pagina:
                params["pageToken"] = pagina
            dados = self._chamar("playlistItems", params)
            for item in dados.get("items", []):
                videos.append({"id": item["contentDetails"]["videoId"], "titulo": item["snippet"]["title"],
                               "publicado_em": item["contentDetails"].get("videoPublishedAt")})
            pagina = dados.get("nextPageToken")
            if not pagina:
                break
        return videos
