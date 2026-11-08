"""Validação do projeto.json do motor do mapa, antes de gastar tempo de render (referência em motores/mapa/PROJETO.md)."""
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

TIPOS = Literal["territorio", "frota", "zonas", "titulo", "faixa", "rotulo", "icone", "seta", "regua",
                "cartao", "grafico", "medalhao", "pergaminho", "barras", "escurecer"]


class Elemento(BaseModel):
    model_config = ConfigDict(extra="allow")  # cada tipo tem os seus campos (ver PROJETO.md)
    tipo: TIPOS


class Cena(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    texto: str
    fala: str | None = None
    camera: tuple[float, float, float]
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
        lon, lat, zoom = v
        if not (-14 <= lon <= 46 and 0 <= lat <= 72):
            raise ValueError(f"câmera fora do mapa ({lon}, {lat}); o mapa vai de -14 a 46 de longitude e de 0 a 72 de latitude")
        if not 0.5 <= zoom <= 6:
            raise ValueError(f"zoom {zoom} fora do intervalo de 0,5 a 6")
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
        return v


class ProjetoInvalido(Exception):
    pass


PADROES = {"fps": 30, "respiro_inicial": 0.3, "pausa_entre_cenas": 0.12, "respiro_final": 1.2,
           "palavras_por_minuto": 165, "legendas": True}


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
    projeto = {**PADROES, **bruto, "voz": voz, "arquivo_saida": arquivo_saida}
    arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return projeto
