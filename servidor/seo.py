"""A pesquisa de palavras-chave do pacote (tarefa 47): o que as pessoas digitam no YouTube sobre o assunto do vídeo.

Pedido do Wedson em 10/11: "arrumar o SEO do vídeo para ficar bem profissional, as palavras-chave, tudo certinho". Antes
de o Claude escrever o pacote, o painel pergunta ao autocompletar do YouTube (no Brasil, em português) o que vem depois do
assunto do título, e, com a chave do YouTube, quais títulos do tema mais tiveram views. Fica em seo.json, na pasta do
vídeo, e vai no pedido do pacote. Sem internet, o pacote sai assim mesmo, com o aviso.
"""
import json
import re
import unicodedata
import urllib.parse
from collections import Counter
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARQUIVO = "seo.json"
VERSAO = 2  # tarefa 51: a pesquisa feita antes do roteiro, com os nomes da pauta (o pacote reaproveita)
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


# tarefa 51: os nomes do assunto (Panteão, Via Ápia, Cloaca Máxima), com "de", "do", "da" no meio
MAIUSCULA = "A-ZÁÀÂÃÉÊÍÓÔÕÚÇ"
NOME = re.compile(rf"[{MAIUSCULA}][\wÀ-ÿ'\-]+(?:\s+(?:(?:de|do|da|dos|das)\s+)?[{MAIUSCULA}][\wÀ-ÿ'\-]+)*")
NAO_SAO_NOMES = {"tema", "fatos", "pauta", "fontes", "fonte", "roteiro", "notas", "cena", "narração", "título", "conferir",
                 "segundo", "depois", "antes", "hoje", "também", "mas", "então", "aqui", "ali", "assim", "embalagem",
                 # o que o roteiro manda desenhar (a coluna "O que aparece"), que não é assunto
                 "faixa", "corte", "lupa", "cartão", "cartao", "medalhão", "medalhao", "mapa", "seta", "rótulo", "rotulo",
                 "ícone", "icone", "área", "area", "linha", "régua", "regua", "barras", "gráfico", "grafico", "pergaminho",
                 "curtir", "globo", "câmera", "camera", "legenda", "foto", "impacto", "luz", "ambiente", "inscreva-se"}
# o que se busca sobre qualquer assunto: a sugestão com uma destas fica, mesmo sem outra palavra do assunto
COMPLEMENTOS = {"curiosidade", "curiosidades", "explicado", "explicada", "explicacao", "historia", "resumo", "documentario",
                "segredo", "segredos", "misterio", "verdade", "origem", "construcao", "como", "porque", "fatos", "antiga",
                "antigo", "completo", "completa"}


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _palavras(texto: str) -> list[str]:
    """As palavras que dizem o assunto: sem acento, sem as que não dizem nada e sem número solto ("4", "2")."""
    paradas = {_sem_acento(x) for x in PARADAS}
    return [p for p in re.findall(r"[\w\-]+", _sem_acento(texto)) if p not in paradas and len(p) >= 3 and not p.isdigit()]


def nomes_proprios(texto: str) -> list[str]:
    """Os nomes do assunto, do mais citado ao menos (no empate, o que aparece primeiro). A palavra que só começa a frase
    ("Tema", "Segundo") não conta; "O Panteão" vira "Panteão"."""
    contagem: Counter = Counter()
    for linha in texto.splitlines():
        for m in NOME.finditer(linha):
            partes = m.group(0).split()
            while partes and partes[0].lower() in PARADAS:
                partes.pop(0)
            if not partes:
                continue
            nome = " ".join(partes)
            antes = linha[:m.start()].rstrip()
            comeca_frase = (not antes or antes.endswith((".", ":", "!", "?", "-", "#", "*", "|"))) and len(partes) == 1 \
                and len(m.group(0).split()) == 1
            if nome.lower() in NAO_SAO_NOMES or re.fullmatch(r"S\d+[a-z]?", nome) or (comeca_frase and nome.lower() in PARADAS):
                continue
            if comeca_frase and nome.lower() not in _sem_acento(texto.replace(m.group(0), "", 1)):
                continue  # só aparece no começo de uma frase: é palavra comum com maiúscula
            contagem[nome] += 1
    ordem = {nome: i for i, nome in enumerate(reversed(list(contagem)))}
    return sorted(contagem, key=lambda n: (-contagem[n], -ordem[n]))


def sementes(titulo: str, assunto: str = "") -> list[str]:
    """Os termos que vão para o autocompletar: o começo do assunto do título (as 2 primeiras palavras que importam) e os
    nomes próprios dele. "Por que Roma destruiu a própria obra-prima?" dá "roma destruiu" e "roma". Conferido no
    YouTube em 10/11: com 3 palavras ou mais o autocompletar quase nunca responde; com 2, traz "como roma destruiu cartago"."""
    palavras = re.findall(r"[\w][\w\-]*", titulo)
    uteis = [p for p in palavras if p.lower() not in PARADAS]
    lista = [" ".join(p.lower() for p in uteis[:2])] if uteis else []
    for i, p in enumerate(palavras):
        if i > 0 and p[:1].isupper() and p.lower() not in PARADAS and p.lower() not in lista:
            lista.append(p.lower())
    if not assunto:
        return lista[:4]
    # tarefa 51: os nomes da pauta vêm primeiro, sozinhos e junto do assunto do canal (o nome próprio do título): "panteão"
    # sozinho puxa Hollow Knight; "panteão roma" puxa "panteão de roma" (conferido no YouTube em 10/11)
    ancora = next((p.lower() for i, p in enumerate(palavras) if i > 0 and p[:1].isupper() and p.lower() not in PARADAS), None)
    extras: list[str] = []
    for nome in nomes_proprios(assunto):
        n = nome.lower()
        if n == ancora or n in lista or n in extras:
            continue
        extras.append(n)
        if ancora and ancora not in n.split():
            extras.append(f"{n} {ancora}")
        if len(extras) >= 6:
            break
    return (extras + [x for x in lista if x not in extras])[:8]


def pesquisar(pasta: Path, titulo: str, sugestoes, conta=None, curto: bool = False, assunto: str = "",
              vocabulario: str = "") -> dict:
    """A pesquisa, gravada em seo.json. Nada aqui derruba a etapa: o que falhar vira aviso. Curto: os mais vistos são
    Shorts (até 4 minutos). Assunto: a pauta e o roteiro (os nomes viram sementes); vocabulário: o contexto do canal.
    Da semente de uma palavra só fica o que tem outra palavra do assunto ("panteão de roma", e não "panteão hollow
    knight")."""
    dados = {"versao": VERSAO, "sementes": sementes(titulo, assunto), "sugestoes": {}, "mais_vistos": [], "avisos": []}
    do_assunto = set(_palavras(f"{titulo}\n{assunto}\n{vocabulario}"))
    for termo in dados["sementes"]:
        try:
            lista = sugestoes.sugerir(termo)
        except Exception as e:  # noqa: BLE001 (sem internet, ou o Google mudou: a etapa segue sem a pesquisa)
            dados["avisos"].append(f"O autocompletar do YouTube não respondeu ({e}); a etapa seguiu sem essa pesquisa.")
            break
        if len(termo.split()) == 1:
            proprias = set(_palavras(termo))
            lista = [s for s in lista if (set(_palavras(s)) - proprias) & (do_assunto | COMPLEMENTOS)]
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


def ler(pasta: Path) -> dict | None:
    """A pesquisa feita antes do roteiro (tarefa 51), para o pacote reaproveitar. None: não há, é antiga ou veio vazia."""
    try:
        dados = json.loads((pasta / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) and dados.get("versao") == VERSAO and dados.get("sugestoes") else None


ROTULO = r"^[\s>*_\-]*{}[\s*_]*:[\s*_]*(.+?)[\s*_]*$"


def embalagem(roteiro: str) -> dict:
    """O título e a palavra-chave que o roteiro decidiu ("Título: ..." e "Palavra-chave: ..."), ou {} sem eles."""
    achado = {}
    for chave, rotulo in (("titulo", r"t[ií]tulo"), ("palavra_chave", r"palavra[\s-]*chave")):
        if (m := re.search(ROTULO.format(rotulo), roteiro, re.IGNORECASE | re.MULTILINE)):
            achado[chave] = m.group(1).strip().strip('"“”')
    return achado


def abre_com(fala: str, palavra_chave: str, palavras: int = 8) -> bool:
    """A palavra-chave está nas primeiras palavras da fala (o que soa nos três primeiros segundos)?"""
    comeco = " ".join(re.findall(r"[\w\-]+", _sem_acento(fala))[:palavras])
    alvo = " ".join(re.findall(r"[\w\-]+", _sem_acento(palavra_chave)))
    return bool(alvo) and re.search(rf"\b{re.escape(alvo)}\b", comeco) is not None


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
