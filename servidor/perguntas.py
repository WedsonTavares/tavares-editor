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


LIMITE_BYTES = 100_000


def pendentes(pasta: Path, guardar_invalido: bool = True) -> Perguntas | None:
    """As perguntas que o Claude deixou e ainda não foram respondidas.

    Arquivo inválido vai para perguntas/ quando a etapa termina (guardar_invalido); só olhar não mexe nele."""
    arq = pasta / ARQUIVO
    if not arq.exists():
        return None
    try:
        if arq.stat().st_size > LIMITE_BYTES:
            raise ValueError(f"o arquivo passa de {LIMITE_BYTES // 1000} KB")
        return Perguntas.model_validate_json(arq.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None  # outro clique já respondeu e tirou o arquivo da pasta entre a conferência e a leitura
    except (ValidationError, ValueError) as e:
        if isinstance(e, ValidationError):
            erro = e.errors()[0]
            detalhe = f"{'.'.join(str(p) for p in erro['loc']) or 'arquivo'}: {erro['msg'].removeprefix('Value error, ')}"
        else:
            detalhe = str(e).splitlines()[0]
        aviso = f"O Claude deixou um {ARQUIVO} fora do formato combinado ({detalhe[:160]})."
        if guardar_invalido:
            destino = pasta / PASTA / f"invalido-{datetime.now():%Y%m%d-%H%M%S}.json"
            destino.parent.mkdir(exist_ok=True)
            arq.replace(destino)
            aviso += f" Ele ficou guardado em {PASTA}/."
        raise PerguntasInvalidas(aviso) from e


def guardar_respostas(pasta: Path, perguntas: Perguntas, respostas: dict[str, str]) -> Path:
    """Guarda a rodada (perguntas e respostas) em perguntas/ e tira o perguntas.json da pasta do vídeo."""
    destino = pasta / PASTA
    destino.mkdir(exist_ok=True)
    rodada = _proxima_rodada(destino)
    (pasta / ARQUIVO).replace(destino / f"rodada-{rodada:02d}-perguntas.json")
    arquivo = destino / f"rodada-{rodada:02d}-respostas.json"
    arquivo.write_text(json.dumps(respostas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return arquivo


def _proxima_rodada(destino: Path) -> int:
    """O número da rodada seguinte: as respondidas e as descartadas (tarefa 96) contam."""
    return 1 + len(list(destino.glob("rodada-*-respostas.json"))) + len(list(destino.glob("rodada-*-descartada.json")))


def descartar(pasta: Path) -> Path | None:
    """Tarefa 96 (manter como está): as perguntas pendentes vão para perguntas/rodada-NN-descartada.json, sem resposta, e
    o perguntas.json sai da pasta do vídeo. None se não havia perguntas."""
    arq = pasta / ARQUIVO
    if not arq.exists():
        return None
    destino = pasta / PASTA
    destino.mkdir(exist_ok=True)
    final = destino / f"rodada-{_proxima_rodada(destino):02d}-descartada.json"
    arq.replace(final)
    return final


def ultimas_respostas(pasta: Path) -> Path | None:
    arquivos = sorted((pasta / PASTA).glob("rodada-*-respostas.json"))
    return arquivos[-1] if arquivos else None
