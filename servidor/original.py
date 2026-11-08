"""O vídeo original do canal modelo, para o roteiro contar a mesma história (tarefa 28, pedido do Wedson em 08/11:
"a história deve ser a mesma, mesmo que com outras palavras e tradução; visualmente pode ser mais flexível").

Antes do roteiro de um vídeo criado de uma pauta, o painel procura o original pelo título na aba de Shorts (e de vídeos)
do canal modelo, pelo yt-dlp, que só lê listas e legendas, sem baixar vídeo. A legenda vira texto corrido no original.md
da pasta do vídeo, junto com o link e as views. Sem achar (ou com mais de um vídeo de título parecido, para não contar a
história errada), o roteiro segue com a pauta, e o CONTEXTO.md registra por quê.
"""
import html
import re
from pathlib import Path

from servidor import contexto, pautas
from servidor.ytdlp import YtdlpFalhou, YtdlpParado, entradas, url_da_busca

ARQUIVO = "original.md"
PASTA_DO_MODELO = "modelo"  # na pasta do canal: as legendas dos vídeos mais vistos do canal modelo (etapa 4, tarefa 13)
LIMITE_DA_ABA = 300
_TAMANHO_MINIMO_PARA_CONTER = 15
_SOM = re.compile(r"\[(?:music|música|musica|applause|aplausos|laughter|risos|sound|som)[^\]]*\]", re.IGNORECASE)


class TitulosParecidos(Exception):
    pass


def _normal(titulo: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", titulo.lower()).split())


def abas_do_modelo(modelo: str) -> list[str]:
    """A aba de Shorts e a de vídeos do canal modelo, do jeito que ele foi informado (link, @nome ou nome)."""
    m = modelo.strip().rstrip("/")
    if m.startswith("http"):
        base = re.sub(r"/(shorts|videos|featured|streams)$", "", m)
    else:
        base = f"https://www.youtube.com/@{m.lstrip('@')}"
    return [f"{base}/shorts", f"{base}/videos"]


def texto_da_legenda(vtt: str) -> str:
    """A legenda WebVTT vira texto corrido, uma frase por linha. Só conta o texto das falas (o que vem depois da linha de
    tempo de cada bloco): o cabeçalho do YouTube (Kind, Style, ::cue) fica fora, e as linhas que a legenda automática
    repete enquanto rola entram uma vez só."""
    linhas: list[str] = []
    for bloco in re.split(r"\n\s*\n", vtt.replace("\r\n", "\n")):
        partes = bloco.strip().split("\n")
        tempo = next((i for i, l in enumerate(partes) if "-->" in l), None)
        if tempo is None:
            continue
        for bruta in partes[tempo + 1:]:
            linha = html.unescape(re.sub(r"<[^>]+>", "", bruta)).replace("\xa0", " ")
            linha = " ".join(_SOM.sub(" ", linha).split())  # [music], [applause]: som, não fala
            if linha and (not linhas or linhas[-1] != linha):
                linhas.append(linha)
    corrido = " ".join(linhas)
    return "\n".join(f.strip() for f in re.split(r"(?<=[.!?])\s+", corrido) if f.strip())


def achar(ytdlp, modelo: str, titulo: str) -> dict | None:
    """O vídeo do canal modelo com esse título: o igual primeiro (Shorts, depois vídeos); sem igual, o único que contém
    o título. Mais de um parecido: TitulosParecidos, para o roteiro não seguir a história errada."""
    alvo, parecidos, falhas, lidas = _normal(titulo), [], [], 0
    for aba in abas_do_modelo(modelo):
        try:
            videos = entradas(ytdlp.json(aba, LIMITE_DA_ABA))
            lidas += 1
        except YtdlpParado:
            raise
        except YtdlpFalhou as e:
            falhas.append(e)  # canal sem essa aba (o Map Extra só tem Shorts): segue para a outra
            continue
        for v in videos:
            v["link"] = (f"https://www.youtube.com/shorts/{v['id']}" if aba.endswith("/shorts")
                         else f"https://www.youtube.com/watch?v={v['id']}")
            nome = _normal(v["titulo"])
            if nome == alvo:
                return v
            curto, longo = sorted((nome, alvo), key=len)
            if len(curto) >= _TAMANHO_MINIMO_PARA_CONTER and curto in longo:
                parecidos.append(v)
    if not lidas and falhas:
        raise falhas[-1]  # nenhuma aba deu para ler: o motivo é do yt-dlp
    if len(parecidos) > 1:
        raise TitulosParecidos(", ".join(f'"{v["titulo"]}"' for v in parecidos[:3]))
    return parecidos[0] if parecidos else None


def buscar_para_o_video(ytdlp, pasta: Path, pasta_canal: Path, modelo: str, registrar) -> None:
    """Grava o original.md do vídeo criado de uma pauta com original. Nunca falha a etapa: sem achar, registra no
    CONTEXTO.md e o roteiro segue com a pauta (rodar de novo tenta outra vez)."""
    if (pasta / ARQUIVO).exists():
        return
    pauta = pautas.do_video(pasta_canal, pasta)
    titulo = (pauta or {}).get("original")
    if not titulo:
        return
    registrar(f'Procurando o original no canal modelo: "{titulo}"')
    try:
        achado = achar(ytdlp, modelo, titulo)
        vtt = ytdlp.legenda(achado["link"]) if achado else None
    except YtdlpParado:
        return  # o painel está fechando: a etapa volta para a fila e tenta na próxima abertura
    except TitulosParecidos as e:
        motivo = f"mais de um vídeo com título parecido: {e}"
    except YtdlpFalhou as e:
        motivo = str(e)
    except Exception as e:  # noqa: BLE001 - a busca do original nunca derruba o roteiro: ele segue com a pauta
        motivo = f"erro inesperado na busca: {e}"
    else:
        if achado and vtt and (texto := texto_da_legenda(vtt)):
            _escrever(pasta, achado, modelo, texto)
            registrar(f"Original achado ({achado['link']}): a legenda dele está em original.md.")
            return
        motivo = "o vídeo não está nas abas do canal modelo" if not achado else "o vídeo não tem legenda em inglês"
    registrar(f"Não achei o original ({motivo}). O roteiro segue com a pauta.")
    contexto.anexar(pasta, f'Não achei o original "{titulo}" no canal modelo ({motivo}); o roteiro seguiu só a pauta.')


def _escrever(pasta: Path, achado: dict, modelo: str, texto: str) -> None:
    numeros = []
    if achado.get("views"):
        numeros.append(f"{achado['views']:,} views".replace(",", "."))
    if achado.get("duracao"):
        numeros.append(f"{int(achado['duracao'])} segundos")
    (pasta / ARQUIVO).write_text(
        f"# Original: {achado['titulo']}\n\n"
        f"Canal modelo: {modelo}. Link: {achado['link']}" + (f" ({', '.join(numeros)})" if numeros else "") + ".\n\n"
        "## O que o original conta (legenda do YouTube, na ordem)\n\n"
        f"{texto}\n", encoding="utf-8")


def _aba_do_formato(ytdlp, modelo: str, formato: str, limite: int) -> tuple[list[dict], str]:
    """Os vídeos da aba do formato do canal (Shorts no Vertical, vídeos no Longo), ou da outra se essa não existir."""
    shorts, videos = abas_do_modelo(modelo)
    falha = None
    for aba in ([shorts, videos] if formato == "vertical" else [videos, shorts]):
        try:
            lista = entradas(ytdlp.json(aba, limite))
        except YtdlpParado:
            raise
        except YtdlpFalhou as e:
            falha = e
            continue
        for v in lista:
            v["link"] = f"https://www.youtube.com/shorts/{v['id']}" if aba == shorts else f"https://www.youtube.com/watch?v={v['id']}"
        if lista:
            return lista, aba
    if falha:
        raise falha
    return [], ""


def _views(v: dict) -> str:
    return f"{v['views']:,}".replace(",", ".") if v.get("views") else "?"


def legendas_do_modelo(ytdlp, modelo: str, formato: str, destino: Path, registrar, quantos: int = 6) -> list[str]:
    """Etapa 4: a legenda dos vídeos mais vistos do canal modelo, um arquivo por vídeo, e o índice da aba com as views.
    Devolve os nomes dos arquivos gravados (sem legenda, o vídeo fica de fora)."""
    registrar(f"Lendo os vídeos do canal modelo {modelo}.")
    try:
        lista, aba = _aba_do_formato(ytdlp, modelo, formato, LIMITE_DA_ABA)
    except YtdlpFalhou as e:
        registrar(f"Não consegui ler o canal modelo: {e}")
        return []
    destino.mkdir(parents=True, exist_ok=True)
    mais_vistos = sorted(lista, key=lambda v: v.get("views") or 0, reverse=True)
    (destino / "INDICE.md").write_text(f"# Canal modelo {modelo}: os vídeos por views ({aba})\n\n" + "\n".join(
        f"- {_views(v)} views: {v['titulo']} ({v['link']})" for v in mais_vistos[:60]) + "\n", encoding="utf-8")
    gravados = []
    for n, v in enumerate(mais_vistos[:quantos], start=1):
        try:
            vtt = ytdlp.legenda(v["link"])
        except YtdlpParado:
            raise
        except YtdlpFalhou as e:
            registrar(f"Sem a legenda de \"{v['titulo']}\": {e}")
            continue
        if not vtt or not (texto := texto_da_legenda(vtt)):
            continue
        nome = f"{n:02d} - {re.sub(r'[^\w ]', '', v['titulo'])[:60].strip()}.md"
        (destino / nome).write_text(f"# {v['titulo']}\n\n{_views(v)} views. Link: {v['link']}.\n\n{texto}\n", encoding="utf-8")
        gravados.append(nome)
        registrar(f"Legenda de \"{v['titulo']}\" ({_views(v)} views).")
    return gravados


SHORTS_DA_SEMANA = "EgQIAxAJ"  # filtro da busca do YouTube: Shorts enviados esta semana (o da mineração é o do mês)
RECENTES = "recentes.md"


def legendas_ja_baixadas(destino: Path) -> list[str]:
    return sorted(a.name for a in destino.glob("[0-9][0-9] - *.md")) if destino.is_dir() else []


def ler_recentes(destino: Path) -> str:
    try:
        return (destino / RECENTES).read_text(encoding="utf-8")
    except OSError:
        return ""


def recentes_do_modelo(ytdlp, modelo: str, formato: str, destino: Path, registrar, nicho: str = "", quantos: int = 30) -> str:
    """Etapa 5, antes de cada lote: os últimos vídeos do canal modelo com as views de hoje (a aba vem do mais novo) e,
    no Vertical, os Shorts do nicho que mais deram views nesta semana (busca do YouTube). Grava em modelo/recentes.md."""
    partes = []
    registrar(f"Conferindo o que o canal modelo {modelo} postou por último.")
    try:
        lista, _aba = _aba_do_formato(ytdlp, modelo, formato, quantos)
        if lista:
            partes.append(f"Os vídeos mais recentes de {modelo}, do mais novo ao mais antigo:\n"
                          + "\n".join(f"- {_views(v)} views: {v['titulo']}" for v in lista[:quantos]))
    except YtdlpFalhou as e:
        registrar(f"Não consegui ler o canal modelo: {e}")
    if nicho and formato == "vertical":
        registrar(f'Conferindo os Shorts de "{nicho}" desta semana.')
        try:
            achados = sorted(entradas(ytdlp.json(url_da_busca(nicho, SHORTS_DA_SEMANA), 40)), key=lambda v: v.get("views") or 0, reverse=True)
            if achados:
                partes.append(f'Os Shorts de "{nicho}" desta semana que mais deram views:\n'
                              + "\n".join(f"- {_views(v)} views: {v['titulo']} ({v.get('canal') or 'canal?'})" for v in achados[:15]))
        except YtdlpParado:
            raise
        except YtdlpFalhou as e:
            registrar(f"Não consegui a busca da semana: {e}")
    texto = "\n\n".join(partes)
    if texto:
        destino.mkdir(parents=True, exist_ok=True)
        (destino / RECENTES).write_text(f"# Antes do lote de pautas\n\n{texto}\n", encoding="utf-8")
    return texto
