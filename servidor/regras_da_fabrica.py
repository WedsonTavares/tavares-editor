"""As regras gerais da Fábrica que você aprova pela Conversa (tarefa 32).

Ficam em skills/fabrica-videos-dark/regras-aprovadas.md, na pasta de skills que toda conta do Claude enxerga, num arquivo
fora do Git: o botão Atualizar para quando um arquivo do Git muda no PC, e uma regra nova não pode travar a atualização.
A SKILL.md manda ler esse arquivo, e o painel ainda copia as regras em todo pedido, junto da skill do canal.

O arquivo pode ser aberto à mão (para tirar uma regra, por exemplo): o Bloco de Notas pode salvá-lo vazio ou em ANSI.
"""
import os
import re
from datetime import datetime
from pathlib import Path

ARQUIVO = "regras-aprovadas.md"
CABECALHO = ("# Regras aprovadas na Conversa do painel\n\n"
             "Valem para todos os canais, junto com a SKILL.md. O painel grava aqui depois do sim; este arquivo fica fora do Git.\n"
             "Para tirar uma regra, apague a linha dela.\n")
_DATA_E_ORIGEM = re.compile(r"\s*\(\d{2}/\d{2}/\d{4}, [^()]*\)\s*$")  # o "(08/11/2026, pedido de ...)" do fim


def arquivo(pasta_skills: Path) -> Path:
    return pasta_skills / "fabrica-videos-dark" / ARQUIVO


def _texto(arq: Path) -> str:
    dados = arq.read_bytes()
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:  # salvo em ANSI pelo Bloco de Notas
        return dados.decode("cp1252", errors="replace")


def ler(pasta_skills: Path | None) -> list[str]:
    """As regras aprovadas, sem a data e a origem do fim. Sem pasta de skills ou sem arquivo, nenhuma."""
    if pasta_skills is None:
        return []
    try:
        texto = _texto(arquivo(pasta_skills))
    except OSError:
        return []
    return [_DATA_E_ORIGEM.sub("", linha[2:]).strip() for linha in texto.splitlines() if linha.startswith("- ")]


def acrescentar(pasta_skills: Path, regra: str, origem: str) -> bool:
    """Acrescenta a regra no fim, com a data e de onde veio. A regra que já está lá não entra de novo (devolve False):
    um segundo Aprovar não duplica. FileNotFoundError se a skill não estiver na pasta."""
    arq = arquivo(pasta_skills)
    if not arq.parent.is_dir():
        raise FileNotFoundError(arq.parent)
    regra = " ".join(regra.split())
    if regra in ler(pasta_skills):
        return False
    base = (_texto(arq) if arq.exists() else "").rstrip() or CABECALHO.rstrip()
    separador = "\n" if base.splitlines()[-1].startswith("- ") else "\n\n"
    temp = arq.with_suffix(".tmp")
    temp.write_text(f"{base}{separador}- {regra} ({datetime.now():%d/%m/%Y}, {origem})\n", encoding="utf-8")
    os.replace(temp, arq)  # quem lê no meio nunca pega o arquivo pela metade
    return True
