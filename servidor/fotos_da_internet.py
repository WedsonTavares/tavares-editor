"""Fotos e pinturas do Wikimedia Commons para o painel "foto" do mapa (tarefa 48).

Pedido do Wedson em 10/11: "está um cenário muito repetitivo; pode procurar fotos ou animações na internet, sem perder o
centro do vídeo". A IA escreve no projeto o nome do arquivo no Commons ("Pompey the Great.jpg"); o painel confere a licença
(só domínio público, CC0, CC BY e CC BY-SA, as mesmas do documentário: nada de NC, que proíbe o canal monetizado, nem de ND,
que proíbe o tratamento), baixa uma vez em tamanho de tela e guarda em fotos/ da pasta do vídeo, com o crédito em
fotos/creditos.json. O motor lê o arquivo de lá; o pacote põe os créditos na descrição.
"""
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

PASTA, CREDITOS = "fotos", "creditos.json"
API = "https://commons.wikimedia.org/w/api.php"
UA = "TavaresEditor/1.0 (painel local de videos; uso pessoal)"
LARGURA = 1280  # px: a foto ocupa no máximo uns 700 px da tela, com folga para o zoom lento
FOTOS_NO_MAXIMO = 3  # o mapa continua o centro do vídeo


class FotoRecusada(Exception):
    pass


def titulo(imagem: str) -> str:
    """O nome do arquivo no Commons, sem o "File:" ou "Arquivo:" da frente."""
    return re.sub(r"^(file|arquivo|ficheiro):", "", str(imagem).strip(), flags=re.I).strip().replace("_", " ")


def nome_local(imagem: str) -> str:
    base = unicodedata.normalize("NFKD", titulo(imagem)).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9.-]+", "_", Path(base).stem).strip("_")[:80] or "foto"
    return base + ".jpg"


def licenca_livre(licenca: str) -> bool:
    l = licenca.lower().replace("-", " ")
    if re.search(r"\bnc\b|\bnd\b|non commercial|noncommercial|no derivatives|fair use|all rights", l):
        return False
    return "public domain" in l or l.startswith("pd") or "cc0" in l or l.startswith("cc by") or "attribution" in l


def _sem_html(texto: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", texto or "").split())


def consultar(nome: str) -> dict | None:
    """O endereço da miniatura, a licença, o autor e a página do arquivo no Commons (None: não existe)."""
    params = {"action": "query", "format": "json", "prop": "imageinfo", "redirects": 1,
              "iiprop": "url|extmetadata", "iiurlwidth": LARGURA, "iiextmetadatafilter": "LicenseShortName|Artist",
              "titles": "File:" + nome}
    dados = json.loads(baixar(API + "?" + urllib.parse.urlencode(params)).decode("utf-8"))
    for pagina in dados.get("query", {}).get("pages", {}).values():
        info = (pagina.get("imageinfo") or [None])[0]
        if "missing" in pagina or not info:
            return None
        meta = info.get("extmetadata", {})
        return {"url": info.get("thumburl") or info.get("url"), "pagina": info.get("descriptionurl", ""),
                "licenca": _sem_html(meta.get("LicenseShortName", {}).get("value", "")),
                "autor": _sem_html(meta.get("Artist", {}).get("value", ""))}
    return None


def parecidos(nome: str) -> list[str]:
    """Até 3 arquivos do Commons com nome parecido, para a IA corrigir o nome na rodada seguinte."""
    params = {"action": "query", "format": "json", "list": "search", "srnamespace": 6, "srlimit": 3,
              "srsearch": Path(nome).stem}
    try:
        dados = json.loads(baixar(API + "?" + urllib.parse.urlencode(params)).decode("utf-8"))
        return [titulo(r["title"]) for r in dados.get("query", {}).get("search", [])]
    except Exception:  # noqa: BLE001 - a sugestão é só ajuda
        return []


def baixar(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        return r.read()


def nomes_no_projeto(projeto: dict) -> list[str]:
    return [e["imagem"] for c in projeto.get("cenas", []) for e in c.get("elementos", [])
            if isinstance(e, dict) and e.get("tipo") == "foto" and isinstance(e.get("imagem"), str)]


def ler_creditos(pasta: Path) -> dict:
    try:
        return json.loads((pasta / PASTA / CREDITOS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def trazer(pasta: Path, projeto: dict) -> list[str]:
    """Baixa as fotos que faltam. Devolve os problemas (a foto que não existe, sem licença livre ou que não baixou)."""
    from PIL import Image
    import io
    creditos, problemas, mudou = ler_creditos(pasta), [], False
    for imagem in dict.fromkeys(nomes_no_projeto(projeto)):
        nome = titulo(imagem)
        if nome in creditos and (pasta / PASTA / creditos[nome]["arquivo"]).is_file():
            continue
        try:
            info = consultar(nome)
            if info is None:
                sugestoes = parecidos(nome)
                raise FotoRecusada(f"a foto '{nome}' não existe no Wikimedia Commons (use o nome do arquivo, como na página dele)"
                                   + (f"; parecidos: {' | '.join(sugestoes)}" if sugestoes else ""))
            if not licenca_livre(info["licenca"]):
                raise FotoRecusada(f"a foto '{nome}' tem a licença '{info['licenca'] or 'sem licença'}', que não serve "
                                   "(só domínio público, CC0, CC BY ou CC BY-SA)")
            im = Image.open(io.BytesIO(baixar(info["url"]))).convert("RGB")
            if max(im.size) > LARGURA:
                im.thumbnail((LARGURA, LARGURA), Image.LANCZOS)
            (pasta / PASTA).mkdir(parents=True, exist_ok=True)
            arquivo = nome_local(nome)
            im.save(pasta / PASTA / arquivo, quality=92)
            creditos[nome] = {"arquivo": arquivo, "autor": _sem_html(info["autor"])[:120] or "autor desconhecido",
                              "licenca": _sem_html(info["licenca"]), "pagina": info["pagina"]}
            mudou = True
        except FotoRecusada as e:
            problemas.append(str(e))
        except Exception as e:  # noqa: BLE001 - sem internet, o Commons fora do ar, imagem estranha
            problemas.append(f"a foto '{nome}' não baixou do Wikimedia Commons ({e})")
    if mudou:
        (pasta / PASTA / CREDITOS).write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")
    return problemas


def para_a_descricao(pasta: Path, projeto: dict | None = None) -> str:
    """Os créditos das fotos que o vídeo usa, uma linha por foto, para o fim da descrição."""
    creditos = ler_creditos(pasta)
    usadas = [titulo(i) for i in nomes_no_projeto(projeto)] if projeto else list(creditos)
    linhas = [f"{n}: {creditos[n]['autor']}, {creditos[n]['licenca']}, {creditos[n]['pagina']}".rstrip(", ")
              for n in dict.fromkeys(usadas) if n in creditos]
    return "\n".join(linhas)
