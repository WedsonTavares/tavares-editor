"""Gera a textura do mundo para o globo do motor do mapa (tarefa 38), no estilo do mapa base: mar azul manchado, água
rasa mais clara junto da costa com a linha fina, contorno marrom e terra de pergaminho.

Dados: Natural Earth 1:50m (domínio público), terra e lagos, em GeoJSON:
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_lakes.geojson

Uso: python scripts/gerar_mundo.py ne_50m_land.geojson ne_50m_lakes.geojson motores/mapa/assets/mundo.jpg
A textura é equirretangular (longitude -180 a 180, latitude 90 a -90).
"""
import json
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

LARGURA, ALTURA = 6144, 3072
MAR, MAR_RASO, LINHA_RASA = (66, 104, 116), (96, 132, 140), (138, 168, 170)
TERRA, COSTA = (226, 212, 177), (66, 46, 32)


def poligonos(geojson, ate_escala=99):
    for f in json.load(open(geojson, encoding="utf-8"))["features"]:
        if (f["properties"].get("scalerank") or 0) > ate_escala:
            continue  # lago pequeno vira manchinha no globo: só os grandes (Cáspio, Grandes Lagos, Vitória...)
        g = f["geometry"]
        for partes in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            yield partes  # [contorno, buraco, buraco...]


def px(lon, lat):
    return (lon + 180) / 360 * LARGURA, (90 - lat) / 180 * ALTURA


def mascara(geojson, base=None, ate_escala=99):
    m = base or Image.new("L", (LARGURA, ALTURA), 0)
    d = ImageDraw.Draw(m)
    for partes in poligonos(geojson, ate_escala):
        d.polygon([px(*p[:2]) for p in partes[0]], fill=255)
        for buraco in partes[1:]:
            d.polygon([px(*p[:2]) for p in buraco], fill=0)
    return m


def manchas(semente, escala, forca):
    """O manchado do papel: ruído suave em duas escalas, perto de 1."""
    rnd = random.Random(semente)
    out = None
    for div in (escala, escala // 4):
        w, h = LARGURA // div, ALTURA // div
        ruido = Image.new("L", (w, h))
        ruido.putdata([rnd.randint(0, 255) for _ in range(w * h)])
        ruido = ruido.resize((LARGURA, ALTURA), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
        out = ruido if out is None else ImageChops.blend(out, ruido, 0.35)
    return out.point(lambda v: int(128 + (v - 128) * forca))


def tingir(cor, mancha):
    """A cor com o manchado: 128 deixa como está, acima clareia, abaixo escurece (até uns 8%)."""
    canais = [Image.new("L", (LARGURA, ALTURA), c) for c in cor]
    fator = mancha.point(lambda v: int(255 * (0.92 + 0.16 * v / 255)))
    return Image.merge("RGB", [ImageChops.multiply(c, fator).point(lambda v: min(255, int(v * 255 / 235))) for c in canais])


def main(terra_json, lagos_json, saida):
    terra = mascara(terra_json)
    lagos = Image.new("L", (LARGURA, ALTURA), 0)
    mascara(lagos_json, lagos, ate_escala=1)
    terra = ImageChops.subtract(terra, lagos)
    terra = terra.filter(ImageFilter.GaussianBlur(1)).point(lambda v: 255 if v > 127 else 0)
    perto = terra.filter(ImageFilter.GaussianBlur(6))  # a água rasa junto da costa, como no mapa base
    raso = perto.point(lambda v: 255 if 40 < v < 128 else 0).filter(ImageFilter.GaussianBlur(2))
    faixa = perto.point(lambda v: 255 if 30 < v < 44 else 0).filter(ImageFilter.GaussianBlur(0.8))
    mundo = tingir(MAR, manchas(7, 96, 1.0))
    mundo.paste(Image.new("RGB", mundo.size, MAR_RASO), (0, 0), raso.point(lambda v: int(v * 0.55)))
    mundo.paste(Image.new("RGB", mundo.size, LINHA_RASA), (0, 0), faixa.point(lambda v: int(v * 0.6)))
    mundo.paste(tingir(TERRA, manchas(11, 128, 0.9)), (0, 0), terra)
    costa = ImageChops.subtract(terra.filter(ImageFilter.MaxFilter(5)), terra.filter(ImageFilter.MinFilter(3)))
    mundo.paste(Image.new("RGB", mundo.size, COSTA), (0, 0), costa.filter(ImageFilter.GaussianBlur(0.7)))
    mundo.save(saida, quality=86, optimize=True)
    print("textura gravada em", saida, mundo.size)


if __name__ == "__main__":
    main(*sys.argv[1:4])
