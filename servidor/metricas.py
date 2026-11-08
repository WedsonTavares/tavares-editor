"""Métricas de cada vídeo (etapa 12) e o placar do canal (decisão Q26).

Cada vídeo guarda na própria pasta:
- publicacao.json: o link e o código do vídeo no YouTube, a retenção e a taxa de cliques (digitadas, vêm do Studio)
  e a sua decisão (validou ou não, e por quê);
- metricas.json: as leituras, cada uma com a data, da mais antiga para a mais nova. O Short 01 já chega com a do
  primeiro dia (tarefa 15).
O vídeo do painel é ligado ao do YouTube pelo código de 11 letras, que nunca muda. Sem link colado, a primeira ligação é
pelo título publicado (o do pacote), e daí em diante vale o código.
"""
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

PUBLICACAO, LEITURAS = "publicacao.json", "metricas.json"
META = (10, 15)
REGRA = ("Regra da Fábrica: testar de 10 a 15 vídeos antes de escalar ou descartar o canal. Um vídeo que pegou pede "
         "variações do mesmo tema e do mesmo título; nada pegou em 15, encerrar e voltar à mineração.")
MONETIZACAO = ("A partir de 01/02/2027, canal novo só de Shorts precisa de 1.000 inscritos e 20 milhões de views em 90 dias "
               "para monetizar, e só recebe a receita dos Shorts quem fizer 10 milhões de views a cada 90 dias.")


def ler_publicacao(pasta: Path) -> dict:
    try:
        return json.loads((pasta / PUBLICACAO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def gravar_publicacao(pasta: Path, **campos) -> dict:
    dados = {**ler_publicacao(pasta), **campos}
    (pasta / PUBLICACAO).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return dados


def leituras(pasta: Path) -> list[dict]:
    try:
        dados = json.loads((pasta / LEITURAS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return dados if isinstance(dados, list) else []


def anotar(pasta: Path, numeros: dict) -> dict:
    leitura = {"data": datetime.now().isoformat(timespec="minutes"), "visualizacoes": numeros["visualizacoes"],
               "curtidas": numeros["curtidas"], "comentarios": numeros["comentarios"], "fonte": "YouTube Data API"}
    (pasta / LEITURAS).write_text(json.dumps(leituras(pasta) + [leitura], ensure_ascii=False, indent=2), encoding="utf-8")
    return leitura


def titulo_publicado(pasta: Path, titulo_do_painel: str) -> str:
    try:
        return json.loads((pasta / "pacote.json").read_text(encoding="utf-8"))["titulo"]
    except (OSError, ValueError, KeyError):
        return titulo_do_painel


def normalizar(titulo: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", titulo.casefold()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento))


def ligar_pelo_titulo(videos: list[dict], no_youtube: list[dict]) -> dict[int, str]:
    """{id do vídeo no painel: código no YouTube}. Vale o link colado; sem ele, o título publicado igual, se for único."""
    ligados = {v["id"]: v["youtube_id"] for v in videos if v.get("youtube_id")}
    usados = set(ligados.values())
    por_titulo: dict[str, list[str]] = {}
    for y in no_youtube:
        por_titulo.setdefault(normalizar(y["titulo"]), []).append(y["id"])
    for v in videos:
        if v["id"] in ligados:
            continue
        candidatos = [i for i in por_titulo.get(normalizar(v["titulo_publicado"]), []) if i not in usados]
        if len(candidatos) == 1:
            ligados[v["id"]] = candidatos[0]
            usados.add(candidatos[0])
    return ligados


def linha_do_placar(video: dict) -> dict:
    pasta = Path(video["pasta"])
    publicacao, todas = ler_publicacao(pasta), leituras(pasta)
    ultima = todas[-1] if todas else {}
    return {"id": video["id"], "numero": video["numero"], "titulo": video["titulo"], "youtube_id": publicacao.get("youtube_id"),
            "visualizacoes": ultima.get("visualizacoes"), "curtidas": ultima.get("curtidas"),
            "comentarios": ultima.get("comentarios"), "lido_em": ultima.get("data"),
            "retencao": publicacao.get("retencao"), "ctr": publicacao.get("ctr"), "decisao": publicacao.get("decisao")}
