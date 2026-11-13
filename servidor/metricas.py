"""Métricas de cada vídeo (etapa 12) e o placar do canal (decisão Q26).

Cada vídeo guarda na própria pasta:
- publicacao.json: o link e o código do vídeo no YouTube, o que você digita do Studio (visto x deslizado, views
  engajadas, retenção e taxa de cliques) e a sua decisão (validou ou não, e por quê);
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


def validado_em(pasta: Path):
    """Quando o vídeo foi marcado como validado na etapa 12 (a regra dos 30 dias da skill do canal), ou None."""
    from datetime import datetime
    p = ler_publicacao(pasta)
    if p.get("decisao") != "validou" or not p.get("decidido_em"):
        return None
    try:
        return datetime.fromisoformat(p["decidido_em"])
    except ValueError:
        return None


FORA_DO_PAINEL = "youtube-fora-do-painel.json"  # na pasta do canal: o que está no YouTube e não veio do painel


def _todas_as_leituras(pasta: Path) -> list[dict]:
    try:
        dados = json.loads((pasta / LEITURAS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return dados if isinstance(dados, list) else []


def leituras(pasta: Path) -> list[dict]:
    """As leituras deste vídeo: as do código do YouTube ligado agora e as anotadas à mão (sem código, como a do
    primeiro dia do Short 01). Se o link foi trocado, as do vídeo errado ficam no arquivo, mas não contam."""
    atual = ler_publicacao(pasta).get("youtube_id")
    return [l for l in _todas_as_leituras(pasta) if l.get("youtube_id") in (None, atual)]


def anotar(pasta: Path, youtube_id: str, numeros: dict) -> dict:
    leitura = {"data": datetime.now().isoformat(timespec="minutes"), "youtube_id": youtube_id,
               "visualizacoes": numeros["visualizacoes"], "curtidas": numeros["curtidas"],
               "comentarios": numeros["comentarios"], "fonte": "YouTube Data API"}
    (pasta / LEITURAS).write_text(json.dumps(_todas_as_leituras(pasta) + [leitura], ensure_ascii=False, indent=2), encoding="utf-8")
    return leitura


DO_STUDIO = ("visto", "engajadas", "retencao", "ctr")


def gravar_do_studio(pasta: Path, **digitados) -> None:
    """O que vem do Studio muda com o tempo: cada vez que você digita, fica no histórico com a data. Num Short, o que decide
    é o "visto x deslizado" (a parte que ficou em vez de passar) e as views engajadas (12/11): desde 31/03/2025 a view do
    Short conta no primeiro quadro, e a engajada é a que vale para comparar e para monetizar."""
    publicacao = ler_publicacao(pasta)
    campos = {c: digitados[c] if digitados.get(c) is not None else publicacao.get(c) for c in DO_STUDIO}
    historico = publicacao.get("do_studio", []) + [{"data": datetime.now().isoformat(timespec="minutes"), **campos}]
    gravar_publicacao(pasta, **campos, do_studio=historico)


def titulo_publicado(pasta: Path) -> str | None:
    """O título com que o vídeo foi publicado: o do pacote (etapa 11). Sem pacote, não dá para saber."""
    try:
        return json.loads((pasta / "pacote.json").read_text(encoding="utf-8"))["titulo"]
    except (OSError, ValueError, KeyError):
        return None


def normalizar(titulo: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", titulo.casefold()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento))


def ligar_ao_youtube(videos: list[dict], no_youtube: list[dict]) -> tuple[dict[int, str], list[int], list[int]]:
    """Liga cada vídeo do painel ao do YouTube: pelo código do link colado ou, sem ele, pelo título publicado igual.
    Título que se repete (no painel ou no YouTube) não liga: na dúvida, você cola o link.
    Devolve {vídeo: código}, os ligados agora pelo título e os publicados que ficaram sem ligação."""
    ligados = {v["id"]: v["youtube_id"] for v in videos if v.get("youtube_id")}
    usados = set(ligados.values())
    no_painel: dict[str, list[int]] = {}
    for v in videos:
        if v["id"] not in ligados and v.get("titulo_publicado"):
            no_painel.setdefault(normalizar(v["titulo_publicado"]), []).append(v["id"])
    no_yt: dict[str, list[str]] = {}
    for y in no_youtube:
        if y["id"] not in usados:
            no_yt.setdefault(normalizar(y["titulo"]), []).append(y["id"])
    agora, sem_ligacao = [], []
    for titulo, ids in no_painel.items():
        candidatos = no_yt.get(titulo, [])
        if len(ids) == 1 and len(candidatos) == 1:
            ligados[ids[0]] = candidatos[0]
            agora.append(ids[0])
        else:
            sem_ligacao += ids
    return ligados, agora, sem_ligacao


def rotulo(video: dict) -> str:
    return f"{video['numero']:02d} - {video['titulo']}"


def atualizar_canal(conta, canal: dict, videos: list[dict]) -> dict:
    """Lê do YouTube todos os vídeos do canal de uma vez (uns 2 ou 3 pontos de cota) e anota em cada vídeo do painel."""
    antes = conta.usado()
    no_youtube = conta.envios(canal["youtube_uploads"])
    for v in videos:
        pasta = Path(v["pasta"])
        v["youtube_id"], v["titulo_publicado"] = ler_publicacao(pasta).get("youtube_id"), titulo_publicado(pasta)
    ligados, agora, sem_ligacao = ligar_ao_youtube(videos, no_youtube)
    numeros = conta.numeros(sorted(set(ligados.values()))) if ligados else {}
    lidos = 0
    for v in videos:
        pasta, youtube_id = Path(v["pasta"]), ligados.get(v["id"])
        if v["id"] in agora:  # daqui em diante vale o código, e o link aparece na aba Métricas para você conferir
            gravar_publicacao(pasta, link=f"https://youtu.be/{youtube_id}", youtube_id=youtube_id)
        if youtube_id in numeros:
            anotar(pasta, youtube_id, numeros[youtube_id])
            lidos += 1
    fora = [y for y in no_youtube if y["id"] not in set(ligados.values())]
    (Path(canal["pasta"]) / FORA_DO_PAINEL).write_text(json.dumps(fora, ensure_ascii=False, indent=2), encoding="utf-8")
    por_id = {v["id"]: v for v in videos}
    return {"lidos": lidos, "unidades": conta.usado() - antes, "fora_do_painel": len(fora),
            "ligados_agora": [rotulo(por_id[i]) for i in agora], "sem_ligacao": [rotulo(por_id[i]) for i in sem_ligacao]}


_PEDE_LIKE = re.compile(r"\blike\b|\binscrev|\binscri[cç]", re.IGNORECASE)  # "curta" ficou de fora: é também "uma história curta"


def abertura_e_fim(pasta: Path) -> tuple[str | None, str | None]:
    """Como o vídeo abre (com "pergunta" ou "afirmação") e termina ("pede like", "pergunta" ou "fecho"), lido da fala do
    roteiro aprovado, para o placar comparar com número (12/11). Sem roteiro.md (o vídeo do meu material), nada."""
    from servidor.repeticao import falas_do_roteiro
    try:
        falas = [f for _lugar, f in falas_do_roteiro((pasta / "roteiro.md").read_text(encoding="utf-8")) if f.strip()]
    except OSError:
        return None, None
    if not falas:
        return None, None
    primeira = re.split(r"(?<=[.!?…])\s", falas[0].strip(), maxsplit=1)[0]
    ultima = falas[-1]
    abertura = "pergunta" if primeira.rstrip().endswith("?") else "afirmação"
    fim = "pede like" if _PEDE_LIKE.search(ultima) else "pergunta" if "?" in ultima else "fecho"
    return abertura, fim


def linha_do_placar(video: dict) -> dict:
    pasta = Path(video["pasta"])
    publicacao, todas = ler_publicacao(pasta), leituras(pasta)
    ultima = todas[-1] if todas else {}
    abertura, fim = abertura_e_fim(pasta)
    return {"id": video["id"], "numero": video["numero"], "titulo": video["titulo"], "youtube_id": publicacao.get("youtube_id"),
            "visualizacoes": ultima.get("visualizacoes"), "curtidas": ultima.get("curtidas"),
            "comentarios": ultima.get("comentarios"), "lido_em": ultima.get("data"),
            **{c: publicacao.get(c) for c in DO_STUDIO}, "abertura": abertura, "fim": fim,
            "custo_ia": custo_da_ia(pasta), "tempo_s": tempo_do_video(pasta), "decisao": publicacao.get("decisao")}


def tempo_do_video(pasta: Path) -> int | None:
    """13/11: o tempo de criação do vídeo (a soma das rodadas das etapas, dos logs), ou None sem logs."""
    from servidor import tempo_de_criacao
    r = tempo_de_criacao.resumo(pasta)
    return r["trabalho_s"] if r else None


def custo_da_ia(pasta: Path) -> float | None:
    """12/11: o custo equivalente (US$) de todo o Claude que o vídeo usou, para comparar com o retorno. None sem registro
    (os vídeos feitos antes do registro)."""
    from servidor import uso_da_ia
    r = uso_da_ia.resumo(pasta)
    return round(r["custo_usd"], 4) if r else None


def os_que_pegaram(videos: list[dict], quantos: int = 3) -> str:
    """12/11 (pedido do Wedson: otimizar com base em evidências): os vídeos do nosso canal com mais views na leitura mais
    nova, com a parte do canal que cada um fez, para as pautas novas fazerem variações deles. Vazio sem leitura."""
    linhas = [(linha_do_placar(v), v) for v in videos]
    com_views = [(l, v) for l, v in linhas if l["visualizacoes"]]
    total = sum(l["visualizacoes"] for l, _v in com_views)
    melhores = sorted(com_views, key=lambda lv: -lv[0]["visualizacoes"])[:quantos]
    return "\n".join(f'- {l["numero"]:02d}. "{titulo_publicado(Path(v["pasta"])) or v["titulo"]}": '
                     f'{format(l["visualizacoes"], ",").replace(",", ".")} views, {l["visualizacoes"] / total:.0%} do canal'
                     for l, v in melhores)


def placar(canal: dict, videos: list[dict]) -> dict:
    linhas = [linha_do_placar(v) for v in videos]
    try:
        fora = json.loads((Path(canal["pasta"]) / FORA_DO_PAINEL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fora = []
    return {"canal_youtube": canal.get("youtube_link"),
            # as versões de gancho (tarefa 24) testam o começo de um vídeo, não um vídeo novo: não contam na regra dos 10 a 15
            "testados": sum(1 for v, l in zip(videos, linhas) if v.get("relacao") != "gancho"
                            and (l["visualizacoes"] is not None or l["decisao"])),
            "meta": list(META), "regra": REGRA, "monetizacao": MONETIZACAO if canal["formato"] == "vertical" else None,
            "videos": linhas, "fora_do_painel": fora}
