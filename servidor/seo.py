"""A pesquisa de palavras-chave do pacote (tarefa 47): o que as pessoas digitam no YouTube sobre o assunto do vídeo.

Pedido do Wedson em 10/11: "arrumar o SEO do vídeo para ficar bem profissional, as palavras-chave, tudo certinho". Antes
de o Claude escrever o pacote, o painel pergunta ao autocompletar do YouTube (no Brasil, em português) o que vem depois do
assunto do título, e, com a chave do YouTube, quais títulos do tema mais tiveram views. Fica em seo.json, na pasta do
vídeo, e vai no pedido do pacote. Sem internet, o pacote sai assim mesmo, com o aviso.
"""
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARQUIVO = "seo.json"
AUTOCOMPLETAR = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=pt-BR&gl=BR&q={}"
SUGESTOES_POR_TERMO = 10
DIAS_DOS_MAIS_VISTOS = 180
CUSTO_DOS_MAIS_VISTOS = 101  # a busca (100 unidades) e os números dos vídeos (1)
FOLGA_DO_INSPETOR = 2000  # a cota que fica livre para a pesquisa de nichos: o pacote nunca come o fim dela
PARADAS = {"a", "à", "às", "ao", "aos", "as", "o", "os", "um", "uma", "uns", "umas", "de", "da", "do", "das", "dos", "e", "é",
           "em", "no", "na", "nos", "nas", "por", "pra", "para", "pelo", "pela", "com", "como", "que", "se", "seu", "sua",
           "seus", "suas", "foi", "era", "quem", "qual", "quando", "onde", "porque", "mais", "muito", "isso", "esse",
           "essa", "este", "esta", "você", "vc", "the", "of", "and", "in", "to", "vs"}


class SugestoesDoYouTube:
    """O autocompletar do YouTube, o mesmo da caixa de busca (sem chave e sem cota)."""

    def sugerir(self, termo: str) -> list[str]:
        # o espaço no fim pede a palavra inteira: "roma" sozinho completa para "romance", "roma " para "roma antiga"
        pedido = urllib.request.Request(AUTOCOMPLETAR.format(urllib.parse.quote(termo.strip() + " ")),
                                        headers={"User-Agent": "TavaresEditor/1.0"})
        with urllib.request.urlopen(pedido, timeout=8) as resposta:
            dados = json.loads(resposta.read().decode("utf-8", errors="replace"))
        return [str(s) for s in (dados[1] if isinstance(dados, list) and len(dados) > 1 else [])][:SUGESTOES_POR_TERMO]


def sementes(titulo: str) -> list[str]:
    """Os termos que vão para o autocompletar: o começo do assunto do título (as 2 primeiras palavras que importam) e os
    nomes próprios dele. "Por que Roma destruiu a própria obra-prima?" dá "roma destruiu" e "roma". Conferido no
    YouTube em 10/11: com 3 palavras ou mais o autocompletar quase nunca responde; com 2, traz "como roma destruiu cartago"."""
    palavras = re.findall(r"[\w][\w\-]*", titulo)
    uteis = [p for p in palavras if p.lower() not in PARADAS]
    lista = [" ".join(p.lower() for p in uteis[:2])] if uteis else []
    for i, p in enumerate(palavras):
        if i > 0 and p[:1].isupper() and p.lower() not in PARADAS and p.lower() not in lista:
            lista.append(p.lower())
    return lista[:4]


def pesquisar(pasta: Path, titulo: str, sugestoes, conta=None, curto: bool = False) -> dict:
    """A pesquisa, gravada em seo.json. Nada aqui derruba o pacote: o que falhar vira aviso. Curto: os mais vistos são
    Shorts (até 4 minutos)."""
    dados = {"sementes": sementes(titulo), "sugestoes": {}, "mais_vistos": [], "avisos": []}
    for termo in dados["sementes"]:
        try:
            lista = sugestoes.sugerir(termo)
        except Exception as e:  # noqa: BLE001 (sem internet, ou o Google mudou: o pacote sai sem a pesquisa)
            dados["avisos"].append(f"O autocompletar do YouTube não respondeu ({e}); o pacote saiu sem essa pesquisa.")
            break
        if lista:
            dados["sugestoes"][termo] = lista
    if conta is not None and dados["sementes"]:
        dados["mais_vistos"] = _mais_vistos(conta, dados["sementes"][0], dados["avisos"], curto)
    (pasta / ARQUIVO).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return dados


def _mais_vistos(conta, termo: str, avisos: list[str], curto: bool) -> list[dict]:
    """Os títulos do tema com mais views no Brasil nos últimos meses (só com a chave e com cota sobrando)."""
    from servidor.youtube import LIMITE_DO_DIA
    try:
        if conta.chave() is None or conta.usado() + CUSTO_DOS_MAIS_VISTOS > LIMITE_DO_DIA - FOLGA_DO_INSPETOR:
            return []
        desde = datetime.now(timezone.utc) - timedelta(days=DIAS_DOS_MAIS_VISTOS)
        achados = conta.buscar(termo, desde, "short" if curto else None, "pt", "BR")[:10]
        numeros = conta.numeros([v["id"] for v in achados]) if achados else {}
        lista = [{"titulo": v.get("titulo", ""), "canal": v.get("canal"), "views": (numeros.get(v["id"]) or {}).get("visualizacoes")}
                 for v in achados]
        return sorted(lista, key=lambda v: -(v["views"] or 0))
    except Exception as e:  # noqa: BLE001
        avisos.append(f"A busca dos títulos mais vistos não deu certo ({e}).")
        return []


def para_o_pedido(dados: dict) -> str:
    """A pesquisa no texto do pedido do pacote."""
    linhas = ["Pesquisa de palavras-chave (o que as pessoas digitam na busca do YouTube, no Brasil, feita agora):"]
    if dados.get("sugestoes"):
        for termo, lista in dados["sugestoes"].items():
            linhas.append(f'- "{termo}": ' + "; ".join(lista))
    else:
        linhas.append("- (sem a pesquisa desta vez: " + " ".join(dados.get("avisos") or ["sem resposta"]) + ")")
    if dados.get("mais_vistos"):
        linhas.append("Títulos do tema com mais views no Brasil nos últimos meses (para ver o que chama, não para copiar):")
        for v in dados["mais_vistos"][:8]:
            views = f"{v['views']:,}".replace(",", ".") if v.get("views") is not None else "?"
            linhas.append(f'- "{v["titulo"]}" ({views} views)')
    return "\n".join(linhas)
