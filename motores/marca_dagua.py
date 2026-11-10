"""A marca d'água do canal (tarefa 41), a mesma nos três motores (mapa, documentário e meu material).

Pedido do Wedson em 09/11: "uma pequena marca d'água minha, para ninguém ficar copiando", "bem discreto, para não
atrapalhar os Shorts; não pode atrapalhar a visão". O @ do canal, gravado na imagem: pequeno, branco meio transparente com
uma sombra leve, no alto à esquerda. No Short fica abaixo da barra de cima e longe dos botões da direita, do título do
YouTube (embaixo) e da legenda; no vídeo deitado, no canto de cima.

O painel deixa o texto em marca-dagua.json na pasta do vídeo antes de cada desenho. Sem o arquivo, nada muda.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ARQUIVO = "marca-dagua.json"
FONTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa", "fontes", "Montserrat-SemiBold.ttf")
TAMANHO = 0.026      # da menor medida da tela: 28 px numa tela de 1080
OPACIDADE = 0.42     # o branco do texto: aparece sem tapar o que está atrás
SOMBRA = 0.35        # a sombra que deixa o texto legível em fundo claro
MARGEM_X = 0.045     # da menor medida
ALTURA_NO_SHORT = 0.06   # do alto da tela, no vertical: abaixo da barra de cima do YouTube
ALTURA_NO_LONGO = 0.045  # da menor medida, no deitado


def ler(pasta) -> str | None:
    """O texto da marca, se o painel deixou o arquivo na pasta do vídeo."""
    try:
        with open(os.path.join(str(pasta), ARQUIVO), encoding="utf-8") as f:
            texto = " ".join(str(json.load(f).get("texto") or "").split())
    except (OSError, ValueError, AttributeError):
        return None
    return texto[:60] or None


def camada(texto: str, largura: int, altura: int) -> Image.Image:
    """A marca numa camada transparente do tamanho da tela, já no lugar: é só colar por cima do quadro."""
    menor = min(largura, altura)
    fonte = ImageFont.truetype(FONTE, max(10, round(menor * TAMANHO)))
    x = round(menor * MARGEM_X)
    y = round(altura * ALTURA_NO_SHORT) if altura > largura else round(menor * ALTURA_NO_LONGO)
    sombra = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    deslocamento = max(1, round(menor * 0.002))
    ImageDraw.Draw(sombra).text((x + deslocamento, y + deslocamento), texto, font=fonte, fill=(0, 0, 0, round(255 * SOMBRA)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(max(1, menor * 0.002)))
    ImageDraw.Draw(sombra).text((x, y), texto, font=fonte, fill=(255, 255, 255, round(255 * OPACIDADE)))
    return sombra


def gravar_png(texto: str, largura: int, altura: int, destino) -> str:
    """A camada da marca num PNG (para o FFmpeg pôr por cima com overlay). Devolve o caminho."""
    camada(texto, largura, altura).save(str(destino))
    return str(destino)
