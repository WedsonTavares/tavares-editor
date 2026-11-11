"""Gera os arquivos do tema satélite do motor do mapa (tarefa 53): o mundo como a NASA fotografou, para o globo e para o
mapa plano, e as fronteiras dos países e dos estados.

Pedido do Wedson em 10/11 (com uma imagem do Brasil em satélite, contorno branco com brilho): "quero o globo com esse
nível no começo; se começar moderno, tem que ser moderno no Short todo; não esqueça o globo animado".

Dados (domínio público):
- NASA Earth Observatory, Blue Marble: Next Generation com relevo e batimetria, julho de 2004, 21600x10800 (2 km por
  pixel). Crédito pedido pela NASA: "NASA Earth Observatory".
  https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/july/world.topo.bathy.200407.3x21600x10800.jpg
- Natural Earth 1:50m, países e estados (admin 0 e admin 1), em GeoJSON:
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_1_states_provinces.geojson

Uso: python scripts/gerar_satelite.py <mundo 21600.jpg> <países.geojson> <estados.geojson> motores/mapa/assets/satelite

Saída:
- blocos/b_<linha>_<coluna>.jpg: o mundo em 8 x 4 blocos de 2700 px (60 px por grau), lidos só onde o vídeo passa;
- globo.jpg: o mundo em 8192x4096, com as fronteiras dos países, para o globo;
- fronteiras.json: os contornos dos países (por código e nome em português) e dos estados, para as linhas finas do mapa
  e para o "destaque".
"""
import json
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw

COLUNAS, LINHAS, LADO = 8, 4, 2700
GLOBO = (8192, 4096)


def chave(nome: str) -> str:
    return unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().lower().strip()


def aneis(geometria: dict) -> list[list[list[float]]]:
    """Os anéis (contornos) de um polígono ou multipolígono, com 2 casas (uns 1 km) e sem ponto repetido."""
    if not geometria:
        return []
    poligonos = [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    saida = []
    for poligono in poligonos:
        for anel in poligono:
            limpo = []
            for lon, lat, *_ in anel:
                p = [round(lon, 2), round(lat, 2)]
                if not limpo or limpo[-1] != p:
                    limpo.append(p)
            if len(limpo) >= 3:
                saida.append(limpo)
    return saida


def main(mundo: Path, paises: Path, estados: Path, destino: Path) -> None:
    Image.MAX_IMAGE_PIXELS = None
    (destino / "blocos").mkdir(parents=True, exist_ok=True)
    im = Image.open(mundo).convert("RGB")
    assert im.size == (COLUNAS * LADO, LINHAS * LADO), im.size
    for linha in range(LINHAS):
        for coluna in range(COLUNAS):
            bloco = im.crop((coluna * LADO, linha * LADO, (coluna + 1) * LADO, (linha + 1) * LADO))
            bloco.save(destino / "blocos" / f"b_{linha}_{coluna}.jpg", quality=86, optimize=True)

    dados_paises = json.load(open(paises, encoding="utf-8"))["features"]
    dados_estados = json.load(open(estados, encoding="utf-8"))["features"]
    fronteiras = {"paises": {}, "nomes": {}, "estados": {}}
    for f in dados_paises:
        p = f["properties"]
        codigo = p["ISO_A3"] if p.get("ISO_A3") not in (None, "-99") else p["ADM0_A3"]
        fronteiras["paises"][codigo] = {"nome": p.get("NAME_PT") or p["NAME"], "aneis": aneis(f["geometry"])}
        for nome in {p.get("NAME_PT"), p.get("NAME"), p.get("NAME_LONG"), codigo}:
            if nome:
                fronteiras["nomes"][chave(nome)] = codigo
    for f in dados_estados:
        p = f["properties"]
        nome = p.get("name_pt") or p.get("name")
        if not nome:
            continue
        fronteiras["estados"][f"{p['adm0_a3']}:{chave(nome)}"] = {"nome": nome, "pais": p["adm0_a3"], "aneis": aneis(f["geometry"])}
    (destino / "fronteiras.json").write_text(json.dumps(fronteiras, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    globo = im.resize(GLOBO, Image.LANCZOS).convert("RGBA")
    linhas = Image.new("RGBA", GLOBO, (0, 0, 0, 0))
    d = ImageDraw.Draw(linhas)
    px = lambda lon, lat: ((lon + 180) / 360 * GLOBO[0], (90 - lat) / 180 * GLOBO[1])  # noqa: E731
    for pais in fronteiras["paises"].values():
        for anel in pais["aneis"]:
            d.line([px(*p) for p in anel], fill=(255, 255, 255, 120), width=3)
    globo.alpha_composite(linhas)
    globo.convert("RGB").save(destino / "globo.jpg", quality=88, optimize=True)
    (destino / "LICENCA.txt").write_text(
        "Imagem do mundo: NASA Earth Observatory, Blue Marble: Next Generation com relevo e batimetria (julho de 2004).\n"
        "Domínio público; a NASA pede o crédito \"NASA Earth Observatory\" (o pacote põe na descrição).\n"
        "Fronteiras: Made with Natural Earth (naturalearthdata.com), domínio público.\n", encoding="utf-8")
    print("ok:", destino)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
