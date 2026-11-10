"""A capa do vídeo (tarefa 47): o quadro mais forte com o texto da capa em letras grandes.

Pedido do Wedson em 10/11: "o título e a foto são a embalagem, têm que ser chamativos" e "criar uma capinha mais
chamativa". O Claude do pacote escolhe o texto (de 2 a 4 palavras, diferente do título), a palavra de destaque e a cena;
o motor desenha a cena sem a legenda (capa-base.png) e aqui o texto entra no alto, branco com contorno preto e a palavra de
destaque em amarelo (o da legenda), sobre um escurecido suave. Embaixo, a imagem fica como está.
"""
import re
import subprocess
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONTE = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "fontes" / "Montserrat-Black.ttf"
ARQUIVO, BASE = "capa.jpg", "capa-base.png"
AMARELO, BRANCO, PRETO = (255, 216, 77), (255, 255, 255), (0, 0, 0)
LINHAS_NO_MAXIMO = 3
DURACAO = re.compile(r"Duration: (\d+):(\d+):([\d.]+)")


class CapaNaoSaiu(Exception):
    pass


def quadro_do_video(video: Path, instante: float | None, destino: Path) -> Path:
    """A base da capa no meu material: um quadro do vídeo final (sem instante, o de 1/3 do vídeo)."""
    from servidor.conferencia_video import achar_ffmpeg
    from servidor.programas import SEM_JANELA
    ffmpeg = achar_ffmpeg()
    if not ffmpeg:
        raise CapaNaoSaiu("sem o ffmpeg para tirar o quadro do vídeo")
    if not video.exists():
        raise CapaNaoSaiu(f"o vídeo final {video.name} não está na pasta")
    if instante is None:
        info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", **SEM_JANELA).stderr
        achado = DURACAO.search(info or "")
        instante = (int(achado[1]) * 3600 + int(achado[2]) * 60 + float(achado[3])) / 3 if achado else 1.0
    destino.unlink(missing_ok=True)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", f"{max(0.0, instante):.2f}", "-i", str(video), "-frames:v", "1",
                    str(destino)], capture_output=True, **SEM_JANELA)
    if not destino.exists():
        raise CapaNaoSaiu(f"o ffmpeg não tirou o quadro de {instante:.1f} s")
    return destino


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper()


def _quebrar(palavras: list[str], fonte: ImageFont.FreeTypeFont, largura: float) -> list[list[str]]:
    linhas: list[list[str]] = [[]]
    for p in palavras:
        teste = " ".join(linhas[-1] + [p])
        if linhas[-1] and fonte.getlength(teste) > largura:
            linhas.append([p])
        else:
            linhas[-1].append(p)
    return linhas


def compor(base: Path, texto: str, destaque: str | None, destino: Path, vertical: bool = True) -> Path:
    """Escreve o texto da capa sobre a base e grava em destino (JPEG). Devolve o destino."""
    largura, altura = (1080, 1920) if vertical else (1280, 720)
    im = ImageOps.fit(Image.open(base).convert("RGB"), (largura, altura), Image.LANCZOS)
    # o escurecido suave no alto, onde o texto entra (até pouco mais da metade da tela)
    fim = int(altura * 0.55)
    sombra = Image.new("L", (1, altura), 0)
    for y in range(fim):
        sombra.putpixel((0, y), int(175 * (1 - y / fim) ** 1.3))
    im.paste(Image.new("RGB", (largura, altura), PRETO), (0, 0), sombra.resize((largura, altura)))
    palavras = texto.upper().split()
    destaques = {_sem_acento(p) for p in (destaque or "").split()}
    tamanho = int(altura * (0.085 if vertical else 0.14))
    while True:  # o maior tamanho em que o texto cabe em até 3 linhas, com 90% da largura
        fonte = ImageFont.truetype(str(FONTE), tamanho)
        linhas = _quebrar(palavras, fonte, largura * 0.9)
        if (len(linhas) <= LINHAS_NO_MAXIMO and max(fonte.getlength(" ".join(l)) for l in linhas) <= largura * 0.9) or tamanho <= 30:
            break
        tamanho = int(tamanho * 0.92)
    d = ImageDraw.Draw(im)
    contorno = max(3, int(tamanho * 0.08))
    espaco = fonte.getlength(" ")
    y = altura * (0.09 if vertical else 0.1)
    for linha in linhas:
        largura_da_linha = fonte.getlength(" ".join(linha))
        x = (largura - largura_da_linha) / 2
        for p in linha:
            cor = AMARELO if _sem_acento(p.strip(".,!?:;")) in destaques else BRANCO
            d.text((x, y), p, font=fonte, fill=cor, stroke_width=contorno, stroke_fill=PRETO)
            x += fonte.getlength(p) + espaco
        y += tamanho * 1.12
    im.save(destino, quality=92)
    return destino
