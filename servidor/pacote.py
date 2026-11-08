"""Pacote de publicação (etapa 11): título, descrição e tags dentro dos limites do YouTube, mais os lembretes.

O painel não envia nada ao YouTube (decisão Q25): você copia os campos e sobe o vídeo no YouTube Studio.
"""
import json
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

ARQUIVO = "pacote.json"
LEMBRETES = [
    'Marque "conteúdo alterado ou sintético" no envio: a narração usa voz clonada.',
    "Confira a miniatura e o título no celular antes de publicar.",
]


class Pacote(BaseModel):
    titulo: str
    descricao: str
    tags: list[str]

    @field_validator("titulo")
    @classmethod
    def titulo_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("o título está vazio")
        if len(v) > 100:
            raise ValueError(f"o título tem {len(v)} caracteres, e o YouTube aceita até 100")
        return v

    @field_validator("descricao")
    @classmethod
    def descricao_ok(cls, v: str) -> str:
        if len(v) > 5000:
            raise ValueError(f"a descrição tem {len(v)} caracteres, e o YouTube aceita até 5.000")
        if "<" in v or ">" in v:
            raise ValueError("a descrição não pode ter < nem > (o YouTube recusa)")
        return v.strip()

    @field_validator("tags")
    @classmethod
    def tags_ok(cls, v: list[str]) -> list[str]:
        v = [" ".join(t.split()) for t in v if t.strip()]
        if sum(len(t) for t in v) + max(0, len(v) - 1) > 500:
            raise ValueError("as tags somam mais de 500 caracteres, o limite do YouTube")
        return v


class PacoteInvalido(Exception):
    pass


def ler(pasta: Path) -> Pacote:
    arq = pasta / ARQUIVO
    if not arq.exists():
        raise PacoteInvalido("O Claude não entregou o pacote.json.")
    try:
        return Pacote.model_validate(json.loads(arq.read_text(encoding="utf-8")))
    except ValidationError as e:
        erro = e.errors()[0]
        raise PacoteInvalido(f"O pacote não serve para o YouTube: {erro['msg'].removeprefix('Value error, ')}.") from e
    except ValueError as e:
        raise PacoteInvalido(f"O pacote.json não é um JSON válido ({e}).") from e
