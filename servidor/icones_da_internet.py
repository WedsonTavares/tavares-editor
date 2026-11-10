"""Ícones que a IA traz da internet (pedido do Wedson em 09/11: "se ela sentir necessidade de alguma coisa, ela pode pegar
na internet").

O motor do mapa tem uns 115 ícones. Quando falta um, a IA procura no game-icons.net (mais de 4.000 ícones, no mesmo estilo
e na mesma licença CC BY 3.0 dos que o motor já usa) e escreve no projeto "autor/nome" (por exemplo "delapouite/dig-hole").
O painel baixa uma vez, converte para a máscara que o motor usa (desenho branco, recortado) e guarda em icones/ da pasta do
vídeo. Só o game-icons.net para os ícones; a foto do Wikimedia Commons vai no painel "foto" (fotos_da_internet, tarefa 48).
"""
import io
import re
import urllib.request
from pathlib import Path

PASTA = "icones"
NOME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*/[a-z0-9]+(?:-[a-z0-9]+)*$")  # autor/nome, sem caminho nem endereço
ENDERECO = "https://game-icons.net/icons/ffffff/000000/1x1/{nome}.png"
TAMANHO = 356  # o lado maior dos ícones do motor


def da_internet(nome) -> bool:
    return isinstance(nome, str) and bool(NOME.match(nome))


def arquivo(pasta: Path, nome: str) -> Path:
    return pasta / PASTA / (nome.replace("/", "--") + ".png")


def baixar(url: str) -> bytes:
    abridor = urllib.request.build_opener()
    abridor.addheaders = [("User-Agent", "tavares-editor (motor do mapa)")]
    with abridor.open(url, timeout=30) as r:
        return r.read()


def nomes_no_projeto(no) -> set[str]:
    """Os ícones "autor/nome" de todo o projeto: elementos, linhas de cartão e o que vai dentro da lupa."""
    achados: set[str] = set()
    if isinstance(no, list):
        for x in no:
            achados |= nomes_no_projeto(x)
    elif isinstance(no, dict):
        if da_internet(no.get("icone")):
            achados.add(no["icone"])
        for valor in no.values():
            if isinstance(valor, (list, dict)):
                achados |= nomes_no_projeto(valor)
    return achados


def trazer(pasta: Path, projeto: dict) -> list[str]:
    """Baixa o que falta. Devolve os ícones que não existem no game-icons.net (ou que não deu para baixar)."""
    from PIL import Image
    faltando = []
    for nome in sorted(nomes_no_projeto(projeto.get("cenas", []))):
        destino = arquivo(pasta, nome)
        if destino.exists():
            continue
        try:
            im = Image.open(io.BytesIO(baixar(ENDERECO.format(nome=nome)))).convert("L")
            caixa = im.point(lambda v: 255 if v > 30 else 0).getbbox()
            if not caixa:
                raise ValueError("imagem vazia")
            im = im.crop(caixa)
            escala = TAMANHO / max(im.size)
            im = im.resize((max(1, round(im.width * escala)), max(1, round(im.height * escala))), Image.LANCZOS)
            destino.parent.mkdir(parents=True, exist_ok=True)
            im.save(destino)
        except Exception:  # noqa: BLE001 - 404, sem internet, arquivo estranho: o ícone fica como "não existe"
            faltando.append(nome)
    return faltando
