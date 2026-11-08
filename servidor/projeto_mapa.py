"""Validação do projeto.json do motor do mapa, antes de gastar tempo de render (referência em motores/mapa/PROJETO.md)."""
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

TIPOS = Literal["territorio", "frota", "zonas", "titulo", "faixa", "rotulo", "icone", "seta", "regua",
                "cartao", "grafico", "medalhao", "pergaminho", "barras", "escurecer", "curtir"]


class Elemento(BaseModel):
    model_config = ConfigDict(extra="allow")  # cada tipo tem os seus campos (ver PROJETO.md)
    tipo: TIPOS


# O mapa base tem 3888x6091 px (3 vezes o zoom 1). Abaixo de 0,95 a tela passaria da borda do mapa; acima de 8 a
# imagem amplia mais de 2,6 vezes e perde nitidez. O Short 01 publicado chegou a 6,5.
ZOOM_MINIMO, ZOOM_MAXIMO = 0.95, 8


class Cena(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    texto: str
    fala: str | None = None
    camera: tuple[float, float, float] | None = None  # sem câmera, a cena continua a da anterior (como o motor faz)
    elementos: list[Elemento] = []

    @field_validator("texto")
    @classmethod
    def texto_ok(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("cena sem texto")
        return v

    @field_validator("camera")
    @classmethod
    def camera_no_mapa(cls, v):
        if v is None:
            return v
        lon, lat, zoom = v
        if not (-14 <= lon <= 46 and 0 <= lat <= 72):
            raise ValueError(f"câmera fora do mapa ({lon}, {lat}); o mapa vai de -14 a 46 de longitude e de 0 a 72 de latitude")
        if not ZOOM_MINIMO <= zoom <= ZOOM_MAXIMO:
            raise ValueError(f"zoom {zoom} fora do intervalo de {ZOOM_MINIMO} a {ZOOM_MAXIMO}".replace(".", ","))
        return v


class ProjetoMapa(BaseModel):
    model_config = ConfigDict(extra="allow")
    titulo: str
    cenas: list[Cena]

    @field_validator("cenas")
    @classmethod
    def cenas_ok(cls, v):
        if not v:
            raise ValueError("o projeto não tem cenas")
        if len({c.id for c in v}) != len(v):
            raise ValueError("há cenas com o mesmo id")
        if v[0].camera is None:
            raise ValueError("a primeira cena precisa de camera: [longitude, latitude, zoom]")
        return v


class ProjetoInvalido(Exception):
    pass


ASSETS = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "assets"
ICONES = {p.stem for p in (ASSETS / "icones").glob("*.png")}
NAVIOS = {p.stem for p in (ASSETS / "navios").glob("*.png")}
CAMADAS = set(json.loads((ASSETS / "mapa_meta.json").read_text(encoding="utf-8")).get("camadas", {}))
COR = re.compile(r"^#[0-9a-fA-F]{6}$")
REFERENCIA_DE_CENA = re.compile(r"^(S\d+[a-z]?)(?=$|[:+\-])")
CAMPOS_DE_TEMPO = ("em", "ate", "queda")


def _numeros(valor, quantos: int) -> bool:
    return isinstance(valor, (list, tuple)) and len(valor) == quantos and all(isinstance(v, (int, float)) for v in valor)


def _posicao(v, na_tela: bool) -> bool:
    """[longitude, latitude] no mapa ou, onde o motor aceita, {"x": ..., "y": ...} na tela."""
    return _numeros(v, 2) or (na_tela and isinstance(v, dict) and _numeros([v.get("x"), v.get("y")], 2))


def _conferir_elementos(projeto: dict) -> list[str]:
    """O que passaria pelo esquema e quebraria o motor: ícone, camada ou navio que não existem, cor ou posição
    inválidas e referência de tempo para uma cena que não existe."""
    ids = {c["id"] for c in projeto["cenas"]}
    problemas: list[str] = []

    def olhar(no, onde: str) -> None:
        if isinstance(no, list):
            for i, x in enumerate(no):
                olhar(x, f"{onde}[{i}]")
            return
        if not isinstance(no, dict):
            return
        if (icone := no.get("icone")) is not None and icone not in ICONES:
            problemas.append(f"{onde}: o ícone '{icone}' não existe")
        if no.get("tipo") == "territorio" and no.get("camada") not in CAMADAS:
            problemas.append(f"{onde}: a camada '{no.get('camada')}' não existe (há: {', '.join(sorted(CAMADAS))})")
        if no.get("tipo") == "frota" and no.get("tipo_navio", "pirata") not in NAVIOS:
            problemas.append(f"{onde}: o navio '{no.get('tipo_navio')}' não existe")
        if (cor := no.get("cor")) is not None and not (isinstance(cor, str) and COR.match(cor)):
            problemas.append(f"{onde}: cor '{cor}' (use #RRGGBB)")
        if "pos" in no and not _posicao(no["pos"], na_tela=True):
            problemas.append(f"{onde}: pos '{no['pos']}' (use [longitude, latitude] ou {{\"x\": ..., \"y\": ...}})")
        for campo in ("de", "para"):  # a seta aceita ponto do mapa ou da tela; a régua, só do mapa (como o motor)
            if campo in no and no.get("tipo") in ("seta", "regua") and not _posicao(no[campo], na_tela=no.get("tipo") == "seta"):
                dica = "[longitude, latitude] ou {\"x\": ..., \"y\": ...}" if no.get("tipo") == "seta" else "[longitude, latitude]"
                problemas.append(f"{onde}: {campo} '{no[campo]}' (use {dica})")
        for campo in CAMPOS_DE_TEMPO:
            if isinstance(ref := no.get(campo), str) and (m := REFERENCIA_DE_CENA.match(ref)) and m.group(1) not in ids:
                problemas.append(f"{onde}: {campo} '{ref}' aponta para a cena {m.group(1)}, que não existe")
        for chave, valor in no.items():
            if isinstance(valor, (list, dict)):
                olhar(valor, f"{onde}.{chave}")

    for c in projeto["cenas"]:
        olhar(c.get("elementos", []), f"cena {c['id']}")
    return problemas


PADROES = {"fps": 30, "respiro_inicial": 0.3, "pausa_entre_cenas": 0.12, "respiro_final": 1.2,
           "palavras_por_minuto": 165, "legendas": True}


def saidas_do_video(arquivo_saida: str) -> tuple[str, str]:
    """O vídeo final e a prévia rápida que o motor grava ao lado dele."""
    return arquivo_saida, arquivo_saida.replace(".mp4", "_previa.mp4")


def validar_e_completar(arquivo: Path, voz: dict, arquivo_saida: str) -> dict:
    """Confere o projeto que o Claude escreveu e põe o que é do painel: a voz do canal e o nome do MP4."""
    try:
        bruto = json.loads(arquivo.read_text(encoding="utf-8"))
        ProjetoMapa.model_validate(bruto)
    except FileNotFoundError as e:
        raise ProjetoInvalido("O Claude não entregou o projeto.json.") from e
    except (ValueError, ValidationError) as e:
        if isinstance(e, ValidationError):
            erro = e.errors()[0]
            onde = ".".join(str(p) for p in erro["loc"])
            detalhe = f"{onde}: {erro['msg'].removeprefix('Value error, ')}"
        else:
            detalhe = str(e).splitlines()[0]
        raise ProjetoInvalido(f"O projeto.json não serve para o motor do mapa ({detalhe[:200]}).") from e
    if (problemas := _conferir_elementos(bruto)):
        raise ProjetoInvalido("O projeto.json usa o que o motor do mapa não tem: " + "; ".join(problemas[:4]) +
                              (f" (e mais {len(problemas) - 4})" if len(problemas) > 4 else "") + ".")
    projeto = {**PADROES, **bruto, "voz": voz, "arquivo_saida": arquivo_saida}
    arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return projeto
