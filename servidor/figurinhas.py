"""Tarefa 61b: as figurinhas e os retratos do visual Atlas, prontos na pasta do vídeo antes do motor.

Pedido do Wedson em 11/11: "personagens bem parecidos com o original, adaptados para a cultura daqui". A IA escreve no projeto
o nome do arquivo no Commons ("imagem", para a pessoa ou a coisa real) ou o pedido em inglês ("gerar", para o objeto ou o
desenho). O painel:
- confere o nome e a licença da foto no Commons, como a foto de hoje (fotos_da_internet), e baixa;
- desenha o pedido no ComfyUI (FLUX.1 schnell) e recorta a figura (BiRefNet);
- grava em figurinhas/ da pasta do vídeo, com o registro.json que o motor lê.
A foto que não serve volta para a IA antes de ligar o ComfyUI; o que já foi preparado não é refeito na revisão.
"""
import json
import re
import unicodedata
import zlib
from contextlib import nullcontext
from pathlib import Path

from servidor import fotos_da_internet

PASTA, REGISTRO = "figurinhas", "registro.json"
# desenhos diferentes por vídeo: o mapa continua o centro, e cada um leva uns segundos na placa. Era 6 elementos; em 13/11 o
# objeto citado na fala também passou a ser figurinha (o vídeo 04 do Lupa já tinha 5 bonequinhos), e o mesmo desenho
# repetido conta uma vez
GERADAS_NO_MAXIMO = 12
# 13/11 (pedido do Wedson: "ele usa vários bonequinhos e coisinhas legais, e não quero que mude; quero apenas que sempre que
# for usar ache um legal pra não ficar fora de faixa como o restante"): todo desenho do vídeo sai com o mesmo acabamento,
# não importa como a IA escreveu o pedido
ESTILO_DAS_FIGURINHAS = "cute 3D cartoon render, vibrant colors, soft studio lighting, plain white background"
# Tarefa 115f (pedido do Wedson em 15/11: os desenhos de época no lugar dos bonecos fofos): no modo história do Atlas 2.0,
# o acabamento dos soldados, dos navios e dos objetos do Isso Virou História, a ilustração 2D pintada à mão
# 15/11, o primeiro teste (o quadro-chave do vídeo 04 do Lupa): "roupas de época" e "corpo inteiro" no estilo faziam o FLUX
# pôr gente em tudo (o sol virou uma tropa; a ampulheta veio com dois monges). O estilo pede só o assunto descrito.
ESTILO_DA_HISTORIA = ("detailed historical illustration, hand-painted 2D strategy game art, period-accurate, muted natural "
                      "colors, clean silhouette, only the described subject and nothing else, no extra people, "
                      "plain white background")


def pedido_do_desenho(gerar: str, historia: bool = False) -> str:
    """O pedido ao ComfyUI: o que a IA pediu, sem o fundo (que entra no estilo), mais o estilo de todas as figurinhas (no
    modo história, o da ilustração de época)."""
    base = re.sub(r",?\s*(?:on (?:a )?)?(?:plain |pure )?white background", "", gerar, flags=re.IGNORECASE).strip().rstrip(",")
    return f"{base}, {ESTILO_DA_HISTORIA if historia else ESTILO_DAS_FIGURINHAS}"
LARGURA_DA_FOTO = 1920  # a figurinha em tela cheia ocupa a tela inteira
TIPOS = ("figurinha", "retrato")


class SemComfyUI(Exception):
    """O ComfyUI não pôde trabalhar (não instalado, sem memória, caiu). É coisa da máquina: a etapa para com o aviso para o
    Wedson, e a IA não troca a figurinha por ícone escondido."""


def chave(no: dict) -> str:
    """A chave no registro: o nome do arquivo no Commons, sem "File:", ou "gerar:" e o pedido. O motor faz a mesma conta
    (chave_da_figurinha, em motores/mapa/mapa_shorts.py)."""
    if no.get("gerar"):
        return "gerar:" + " ".join(str(no["gerar"]).split())
    return fotos_da_internet.titulo(no.get("imagem", ""))


def no_projeto(projeto: dict) -> list[dict]:
    """As figurinhas e os retratos do projeto, um por chave (a mesma foto em dois lugares é preparada uma vez)."""
    vistos = {}
    for cena in projeto.get("cenas", []):
        for no in cena.get("elementos", []):
            if isinstance(no, dict) and no.get("tipo") in TIPOS and (no.get("imagem") or no.get("gerar")):
                k = chave(no)
                if k not in vistos or no.get("tipo") == "figurinha":  # a figurinha precisa do recorte; o retrato, não
                    vistos[k] = no
    return list(vistos.values())


def ler_registro(pasta: Path) -> dict:
    try:
        return json.loads((pasta / PASTA / REGISTRO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _gravar(pasta: Path, registro: dict) -> None:
    (pasta / PASTA / REGISTRO).write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")


def _nome_local(k: str, extensao: str) -> str:
    base = unicodedata.normalize("NFKD", k.removeprefix("gerar:")).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9]+", "_", Path(base).stem if not k.startswith("gerar:") else base).strip("_")[:50] or "figurinha"
    return f"{base}-{zlib.crc32(k.encode()):08x}{extensao}"


def _pronta(pasta: Path, item: dict | None, no: dict, estilo: str = ESTILO_DAS_FIGURINHAS) -> bool:
    """Já preparada: o arquivo existe e, na figurinha da foto, o recorte também. O desenho de outro estilo não vale
    (15/11: o registro antigo, sem o estilo anotado, é o 3D de sempre)."""
    if not item or not (pasta / PASTA / item.get("arquivo", "-")).is_file():
        return False
    if no.get("gerar") and item.get("estilo", ESTILO_DAS_FIGURINHAS) != estilo:
        return False
    return not (no.get("tipo") == "figurinha" and not no.get("gerar") and item.get("arquivo") == item.get("original"))


def _baixar_do_commons(no: dict):
    """A foto do Commons, com o crédito; FotoRecusada com o motivo (e os nomes parecidos) se não servir."""
    from PIL import Image
    import io
    nome = fotos_da_internet.titulo(no["imagem"])
    info = fotos_da_internet.consultar(nome)
    if info is None:
        sugestoes = fotos_da_internet.parecidos(nome)
        raise fotos_da_internet.FotoRecusada(f"a figurinha '{nome}' não existe no Wikimedia Commons (use o nome do arquivo, "
                                             "como na página dele)" + (f"; parecidos: {' | '.join(sugestoes)}" if sugestoes else ""))
    if not fotos_da_internet.licenca_livre(info["licenca"]):
        raise fotos_da_internet.FotoRecusada(f"a figurinha '{nome}' tem a licença '{info['licenca'] or 'sem licença'}', que não "
                                             "serve (só domínio público, CC0, CC BY ou CC BY-SA)")
    im = Image.open(io.BytesIO(fotos_da_internet.baixar(info["url"]))).convert("RGB")
    if max(im.size) > LARGURA_DA_FOTO:
        im.thumbnail((LARGURA_DA_FOTO, LARGURA_DA_FOTO), Image.LANCZOS)
    credito = {"autor": fotos_da_internet._sem_html(info["autor"])[:120] or "autor desconhecido",
               "licenca": fotos_da_internet._sem_html(info["licenca"]), "pagina": info["pagina"]}
    return im, credito


# Tarefa 116i (15/11, as espadas do Chile vieram com um pedaço de lâmina solto no canto): no desenho de época, a parte
# solta menor que isso da maior é sobra do recorte
PEDACO_SOLTO = 0.1


def sem_pedacos_soltos(im):
    """O desenho recortado sem as partes soltas pequenas que o recorte deixou (as grandes, como a segunda espada, ficam)."""
    import cv2
    import numpy as np
    from PIL import Image
    a = np.asarray(im.convert("RGBA")).copy()
    n, rotulos, stats, _ = cv2.connectedComponentsWithStats((a[..., 3] > 20).astype(np.uint8), connectivity=8)
    if n <= 2:
        return im
    areas = stats[1:, cv2.CC_STAT_AREA]
    pequenos = [i + 1 for i, area in enumerate(areas) if area < PEDACO_SOLTO * areas.max()]
    if not pequenos:
        return im
    a[np.isin(rotulos, pequenos), 3] = 0
    return Image.fromarray(a, "RGBA")


def preparar(pasta: Path, projeto: dict, comfy, registrar=lambda _m: None, historia: bool = False) -> list[str]:
    """Deixa em figurinhas/ o que o projeto pede. Devolve os problemas, para a IA corrigir na mesma sessão. "historia":
    o canal no modo história do Atlas 2.0 (tarefa 115f: o desenho sai como ilustração de época)."""
    registro = ler_registro(pasta)
    estilo = ESTILO_DA_HISTORIA if historia else ESTILO_DAS_FIGURINHAS
    faltam = [no for no in no_projeto(projeto) if not _pronta(pasta, registro.get(chave(no)), no, estilo)]
    if not faltam:
        return []
    desenhos = {chave(no) for no in no_projeto(projeto) if no.get("gerar")}
    if len(desenhos) > GERADAS_NO_MAXIMO:
        return [f"{len(desenhos)} figurinhas desenhadas diferentes: no máximo {GERADAS_NO_MAXIMO} por vídeo (o mapa continua "
                "o centro; repita um desenho que já existe, com o mesmo \"gerar\", ou tire o que só enfeita)"]
    precisa_do_comfy = any(no.get("gerar") or no.get("tipo") == "figurinha" for no in faltam)
    if precisa_do_comfy and not comfy.disponivel():
        raise SemComfyUI(f"As figurinhas do Atlas precisam do ComfyUI com o FLUX e o BiRefNet, e ele não está em "
                         f"{comfy.onde()}. Instale lá (ou ponha a pasta na variável TAVARES_COMFYUI) e rode a etapa de novo.")
    # primeiro as fotos do Commons: a que não serve volta para a IA antes de ligar o ComfyUI
    fotos, problemas = {}, []
    for no in faltam:
        if not no.get("gerar"):
            try:
                fotos[chave(no)] = _baixar_do_commons(no)
            except fotos_da_internet.FotoRecusada as e:
                problemas.append(str(e))
            except Exception as e:  # noqa: BLE001 - sem internet, o Commons fora do ar, imagem estranha
                problemas.append(f"a figurinha '{chave(no)}' não baixou do Wikimedia Commons ({e})")
    if problemas:
        return problemas
    (pasta / PASTA).mkdir(parents=True, exist_ok=True)
    try:
        with comfy.sessao(registrar) if precisa_do_comfy else nullcontext():
            for no in faltam:
                k = chave(no)
                if no.get("gerar"):
                    registrar(f"Desenhando a figurinha \"{no['gerar'][:60]}\" no ComfyUI...")
                    gerar = no["gerar"]
                    if no.get("mover") and "facing" not in gerar.lower():  # tarefa 118d: o motor vira para onde ele vai
                        gerar += ", side view, facing right"
                    pedido = pedido_do_desenho(gerar, historia)
                    arquivo = _nome_local(k, ".png")
                    desenho = comfy.gerar(pedido, semente=zlib.crc32(k.encode()))
                    (sem_pedacos_soltos(desenho) if historia else desenho).save(pasta / PASTA / arquivo)  # tarefa 116i
                    registro[k] = {"arquivo": arquivo, "pedido": no["gerar"], "estilo": estilo,
                                   "modelo": "FLUX.1 schnell (Apache 2.0), recortado pelo BiRefNet (MIT)"}
                else:
                    foto, credito = fotos[k]
                    original = _nome_local(k, ".jpg")
                    foto.save(pasta / PASTA / original, quality=92)
                    arquivo = original
                    if no.get("tipo") == "figurinha":
                        registrar(f"Recortando a figurinha \"{k}\" no ComfyUI (BiRefNet)...")
                        arquivo = _nome_local(k, ".png")
                        comfy.recortar(foto).save(pasta / PASTA / arquivo)
                    registro[k] = {"arquivo": arquivo, "original": original, **credito}
                _gravar(pasta, registro)  # o que ficou pronto não se perde se o próximo falhar
    except Exception as e:  # noqa: BLE001 - o ComfyUI que não liga, que falta memória, que cai no meio
        raise SemComfyUI(f"O ComfyUI não preparou as figurinhas ({e}). Feche os programas pesados que não estiver usando ou "
                         "aumente a paginação do Windows, e rode a etapa de novo; o que já ficou pronto não é refeito.") from e
    return []


def para_a_descricao(pasta: Path, projeto: dict | None) -> str:
    """Os créditos das fotos do Commons que viraram figurinha ou retrato, uma linha por foto, para o fim da descrição."""
    registro = ler_registro(pasta)
    linhas = []
    for no in no_projeto(projeto or {}):
        item = registro.get(chave(no))
        if item and not no.get("gerar") and "licenca" in item:
            linhas.append(f"{chave(no)}: {item['autor']}, {item['licenca']}, {item['pagina']}".rstrip(", "))
    return "\n".join(dict.fromkeys(linhas))
