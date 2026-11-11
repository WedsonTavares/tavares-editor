"""Tarefa 60: as bandeiras dos países para o alfinete do visual Atlas ("🇬🇧 Londres"), uma vez, para dentro do motor.

As imagens vêm do flagcdn.com (do Flagpedia), que diz: "Flag images are in the public domain (exempt from copyright). They are
completely free for non-commercial and even commercial use." Cada bandeira fica como assets/bandeiras/<ISO3>.png, com o
mesmo código das fronteiras (assets/satelite/fronteiras.json), para o projeto usar o mesmo nome do país que o "pintar" e o
"destaque" usam.

Uso: python scripts/baixar_bandeiras.py
"""
import json
import sys
import unicodedata
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ASSETS = RAIZ / "motores" / "mapa" / "assets"
DESTINO = ASSETS / "bandeiras"
CODIGOS = "https://flagcdn.com/{lingua}/codes.json"
IMAGEM = "https://flagcdn.com/w160/{iso2}.png"
# os nomes do flagcdn que não batem com os das fronteiras
A_MAO = {"gb": "GBR", "us": "USA", "cd": "COD", "cg": "COG", "ci": "CIV", "kp": "PRK", "kr": "KOR", "la": "LAO", "ru": "RUS",
         "sy": "SYR", "tz": "TZA", "ir": "IRN", "bo": "BOL", "ve": "VEN", "vn": "VNM", "md": "MDA", "mk": "MKD", "cz": "CZE",
         "ps": "PSE", "tw": "TWN", "bn": "BRN", "fm": "FSM", "sz": "SWZ", "tl": "TLS", "va": "VAT", "eh": "ESH",
         "ss": "SSD", "cv": "CPV", "st": "STP", "xk": "KOS", "bl": "BLM", "mf": "MAF", "sh": "SHN"}


def chave(nome: str) -> str:
    return unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().lower().strip()


def baixar(url: str) -> bytes:
    pedido = urllib.request.Request(url, headers={"User-Agent": "tavares-editor (bandeiras do motor)"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return r.read()


def main() -> int:
    fronteiras = json.loads((ASSETS / "satelite" / "fronteiras.json").read_text(encoding="utf-8"))
    nomes = fronteiras["nomes"]
    paises = set(fronteiras["paises"])
    codigos = {}
    for lingua in ("pt", "en"):
        for iso2, nome in json.loads(baixar(CODIGOS.format(lingua=lingua))).items():
            if "-" in iso2:
                continue  # as subdivisões (gb-eng, us-ca) não são países das fronteiras
            iso3 = A_MAO.get(iso2) or nomes.get(chave(nome))
            if iso3 in paises:
                codigos.setdefault(iso3, iso2)
    DESTINO.mkdir(exist_ok=True)
    for iso3, iso2 in sorted(codigos.items()):
        (DESTINO / f"{iso3}.png").write_bytes(baixar(IMAGEM.format(iso2=iso2)))
    (DESTINO / "LICENCA.txt").write_text(
        "Bandeiras do flagcdn.com (Flagpedia.net). Do site: \"Flag images are in the public domain (exempt from copyright). "
        "They are completely free for non-commercial and even commercial use.\" Baixadas por scripts/baixar_bandeiras.py.\n",
        encoding="utf-8")
    faltam = sorted(paises - set(codigos))
    print(f"{len(codigos)} bandeiras em {DESTINO}; sem bandeira: {len(faltam)} {faltam}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
