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
from servidor.ytdlp import YtdlpFalhou, YtdlpParado, entradas

ARQUIVO = "original.md"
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
