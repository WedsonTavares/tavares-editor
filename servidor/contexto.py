"""CONTEXTO.md de cada pasta (decisão Q35): o que foi decidido, as aprovações, o estado e o próximo passo.

Toda etapa do Claude lê o contexto do canal e do vídeo antes de começar e atualiza o do vídeo no fim.
Assim, trocar de conta, de sessão ou de PC não perde nada.
"""
from datetime import datetime
from pathlib import Path

ARQUIVO = "CONTEXTO.md"


def criar(pasta: Path, tipo: str, titulo: str) -> None:
    (pasta / ARQUIVO).write_text(
        f"# Contexto: {tipo} {titulo}\n\n"
        "Formato do handoff: o que foi decidido, as aprovações e os comentários, o estado e o próximo passo.\n"
        "Toda etapa lê este arquivo antes de começar e escreve nele ao terminar.\n\n"
        "## Registro\n\n"
        f"- {_agora()}: {tipo} criado no painel.\n",
        encoding="utf-8")


def anexar(pasta: Path, texto: str) -> None:
    with open(pasta / ARQUIVO, "a", encoding="utf-8") as f:
        f.write(f"- {_agora()}: {texto}\n")


def acrescentar_secao(pasta: Path, titulo: str, corpo: str) -> None:
    """Uma seção fixa (resultados, pautas) antes do Registro: o registro continua no fim, onde as etapas anexam."""
    arq = pasta / ARQUIVO
    texto = arq.read_text(encoding="utf-8")
    secao = f"## {titulo}\n\n{corpo.strip()}\n\n"
    if "## Registro" in texto:
        texto = texto.replace("## Registro", secao + "## Registro", 1)
    else:
        texto = texto.rstrip("\n") + "\n\n" + secao
    arq.write_text(texto, encoding="utf-8")


def marca(pasta: Path) -> tuple[int, int] | None:
    """Tamanho e data do arquivo, para saber se o Claude atualizou o contexto."""
    arq = pasta / ARQUIVO
    return (arq.stat().st_size, arq.stat().st_mtime_ns) if arq.exists() else None


def _agora() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M")
