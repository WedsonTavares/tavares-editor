"""Os vídeos de sucesso do nicho (tarefa 120), no cartão do nicho da pesquisa de nichos.

Pedido do Wedson em 16/11: "tentei escolher vídeos pra criar mas não deu"; "o certo não seria trazer vídeos"; e "ao invés
de pautas, pegue o nicho do canal e traga vídeos muito bem sucedidos e vídeos que estão quentes, ou seja, sucesso".

A coleta vai pela YouTube Data API, com a chave do perfil (cerca de 600 unidades da cota grátis):
- os vídeos dos canais do nicho: os envios de cada um e os maiores que a pesquisa achou;
- a busca pelos títulos dos maiores vídeos do nicho, sem as hashtags, duas vezes: os mais vistos do último ano e os mais
  vistos dos últimos 7 dias.
Daí saem as duas listas: os que mais deram certo (pelas views) e os quentes agora (os 7 dias, pelas views por dia). No
nicho de Shorts, só Shorts. Só roda no clique, e a coleta fica guardada na pasta da pesquisa.
"""
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from servidor.busca_do_dia import DURACAO_DO_SHORT, _data, _latino
from servidor.youtube import ContaDoYouTube, CotaDoDia, CotaDoGoogle, ErroDoYouTube, id_do_video

SUCESSO_DIAS = 365  # os que mais deram certo: o último ano
QUENTE_DIAS = 7     # os quentes agora: a última semana
TERMOS = 3          # as buscas pelos títulos dos maiores vídeos do nicho (100 unidades cada, duas vezes)
POR_LISTA = 15
PASTA = "videos-de-sucesso"
_HASHTAG = re.compile(r"#[^\s#]+")
_SIMBOLOS = re.compile(r"[^\w\s?!.,:;'\"()\-–]", re.UNICODE)


class SemChave(Exception):
    def __init__(self):
        super().__init__("Os vídeos de sucesso precisam da chave do YouTube do perfil: é ela que lê os números de cada vídeo. "
                         "Cadastre a chave no perfil (o guia mostra como, de graça).")


def titulo_limpo(titulo: str) -> str:
    """O título sem as hashtags e sem os emojis: a busca e a sugestão de título do seu vídeo."""
    sem = _SIMBOLOS.sub(" ", _HASHTAG.sub(" ", titulo or ""))
    return " ".join(sem.split())


def termos(candidatos: list[dict]) -> list[str]:
    """Os títulos dos maiores vídeos do nicho, do mais visto para o menos, sem repetir."""
    tops = sorted((t for c in candidatos for t in c.get("top") or []), key=lambda t: t.get("views") or 0, reverse=True)
    lista: list[str] = []
    for t in tops:
        termo = titulo_limpo(t.get("titulo", ""))
        if termo and termo.lower() not in {x.lower() for x in lista}:
            lista.append(termo)
    return lista[:TERMOS]


def coletar(conta: ContaDoYouTube, nicho: dict, candidatos: list[dict], agora: datetime | None = None) -> dict:
    """As duas listas do nicho. `candidatos` são os canais do nicho como a pesquisa guardou (com os maiores vídeos)."""
    agora = agora or datetime.now(timezone.utc)
    if not conta.chave():
        raise SemChave()
    do_nicho = set(nicho.get("canais") or [])
    candidatos = [c for c in candidatos if c.get("canal_id") in do_nicho]
    formatos = Counter(c.get("formato") for c in candidatos)
    curto = formatos["vertical"] >= max(formatos["longo"], 1)
    avisos: list[str] = []
    achados: dict[str, None] = {}  # na ordem em que chegam
    for c in candidatos:
        for t in c.get("top") or []:
            if vid := id_do_video(t.get("link") or ""):
                achados.setdefault(vid)

    def parar_pela_cota(e: Exception) -> None:
        avisos.append(f"A cota do YouTube acabou no meio ({e}). Segui com o que já tinha achado.")

    sem_cota = False
    try:
        if do_nicho:
            for dados in conta.canais(sorted(do_nicho)).values():
                if dados.get("uploads"):
                    for e in conta.envios(dados["uploads"], paginas=1):
                        achados.setdefault(e["id"])
    except (CotaDoDia, CotaDoGoogle) as e:
        parar_pela_cota(e)
        sem_cota = True
    except ErroDoYouTube as e:
        avisos.append(f"Não consegui ler os envios dos canais do nicho ({e}).")
    lista = termos(candidatos)
    for termo in [] if sem_cota else lista:
        try:
            for dias in (SUCESSO_DIAS, QUENTE_DIAS):
                for v in conta.buscar(termo, agora - timedelta(days=dias), duracao="short" if curto else None):
                    achados.setdefault(v["id"])
        except (CotaDoDia, CotaDoGoogle) as e:
            parar_pela_cota(e)
            break
        except ErroDoYouTube as e:
            avisos.append(f'A busca de "{termo}" falhou ({e}).')
    detalhes: dict[str, dict] = {}
    try:
        detalhes = conta.detalhes(list(achados))
    except ErroDoYouTube as e:
        avisos.append(f"Não consegui ler os números dos vídeos ({e}).")
    videos = []
    for vid, d in detalhes.items():
        publicado = _data(d.get("publicado_em"))
        if publicado is None or not _latino(d.get("titulo", "")):
            continue
        if curto and (d.get("duracao_s") or 0) > DURACAO_DO_SHORT:
            continue
        dias = max((agora - publicado).total_seconds() / 86400, 0.0)
        views = d.get("visualizacoes") or 0
        videos.append({"id": vid, "titulo": d.get("titulo", ""), "sugestao": titulo_limpo(d.get("titulo", "")),
                       "canal": d.get("canal"), "canal_id": d.get("canal_id"), "do_nicho": d.get("canal_id") in do_nicho,
                       "views": views, "publicado_em": d.get("publicado_em"), "dias": round(dias, 1),
                       "views_por_dia": int(views / max(dias, 1.0)),
                       "link": f"https://www.youtube.com/shorts/{vid}" if curto else f"https://www.youtube.com/watch?v={vid}"})
    sucesso = sorted((v for v in videos if v["dias"] <= SUCESSO_DIAS), key=lambda v: v["views"], reverse=True)[:POR_LISTA]
    quentes = sorted((v for v in videos if v["dias"] <= QUENTE_DIAS), key=lambda v: v["views_por_dia"], reverse=True)[:POR_LISTA]
    return {"quando": agora.isoformat(timespec="minutes"), "nicho": nicho.get("nome", ""), "formato": "vertical" if curto else "longo",
            "termos": lista, "sucesso": sucesso, "quentes": quentes, "avisos": avisos, "unidades": conta.usado()}


def arquivo(pasta_da_pesquisa: Path, indice: int) -> Path:
    return pasta_da_pesquisa / PASTA / f"nicho-{indice + 1:02d}.json"


def guardar(pasta_da_pesquisa: Path, indice: int, coleta: dict) -> None:
    alvo = arquivo(pasta_da_pesquisa, indice)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_text(json.dumps(coleta, ensure_ascii=False, indent=2), encoding="utf-8")


def ler(pasta_da_pesquisa: Path, indice: int) -> dict | None:
    try:
        return json.loads(arquivo(pasta_da_pesquisa, indice).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
