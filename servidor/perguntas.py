"""Perguntas no meio da etapa (decisão Q20): o protocolo entre o Claude e a tela.

O Claude grava perguntas.json na pasta e termina. O painel mostra o formulário, guarda as perguntas e as
respostas em perguntas/rodada-NN-*.json e retoma a mesma sessão do Claude, que lê as respostas e continua.
"""
import json
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

ARQUIVO = "perguntas.json"
PASTA = "perguntas"


class Pergunta(BaseModel):
    id: str
    titulo: str
    texto: str
    opcoes: list[str] = []
    recomendacao: str
    varias: bool = False


class Perguntas(BaseModel):
    perguntas: list[Pergunta]

    @field_validator("perguntas")
    @classmethod
    def ao_menos_uma(cls, v):
        if not v:
            raise ValueError("a lista de perguntas está vazia")
        if len({p.id for p in v}) != len(v):
            raise ValueError("há perguntas com o mesmo id")
        return v


class PerguntasInvalidas(Exception):
    pass


def pendentes(pasta: Path) -> Perguntas | None:
    """As perguntas que o Claude deixou e ainda não foram respondidas. Arquivo inválido é guardado de lado."""
    arq = pasta / ARQUIVO
    if not arq.exists():
        return None
    try:
        return Perguntas.model_validate_json(arq.read_text(encoding="utf-8"))
    except (ValidationError, ValueError) as e:
        destino = pasta / PASTA / f"invalido-{datetime.now():%Y%m%d-%H%M%S}.json"
        destino.parent.mkdir(exist_ok=True)
        arq.replace(destino)
        primeira = str(e).splitlines()[0][:200]
        raise PerguntasInvalidas(f"O Claude deixou um {ARQUIVO} inválido ({primeira}). Ele ficou guardado em {PASTA}/.") from e


def guardar_respostas(pasta: Path, perguntas: Perguntas, respostas: dict[str, str]) -> Path:
    """Guarda a rodada (perguntas e respostas) em perguntas/ e tira o perguntas.json da pasta do vídeo."""
    destino = pasta / PASTA
    destino.mkdir(exist_ok=True)
    rodada = 1 + len(list(destino.glob("rodada-*-respostas.json")))
    (pasta / ARQUIVO).replace(destino / f"rodada-{rodada:02d}-perguntas.json")
    arquivo = destino / f"rodada-{rodada:02d}-respostas.json"
    arquivo.write_text(json.dumps(respostas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return arquivo


def ultimas_respostas(pasta: Path) -> Path | None:
    arquivos = sorted((pasta / PASTA).glob("rodada-*-respostas.json"))
    return arquivos[-1] if arquivos else None
