"""Tarefa 100, o 3.0: o vídeo longo deitado, feito em takes (pedido do Wedson em 13/11: "fiz o bloco um e vejo se fica bom
[...] bloco um sem defeitos avança pro 2, pode chamar de take 1").

O roteiro do vídeo longo é o roteiro.md de sempre (uma fala por linha), com os takes e os capítulos marcados em "## Roteiro":

    ### Take 1
    #### Capítulo 1: A noite de 24 de fevereiro
    (as falas)
    #### Capítulo 2: ...

Cada take vira um vídeo filho, com a sua aprovação; cada capítulo entra na tela e na descrição do vídeo.
"""
import re
from dataclasses import dataclass, field

TAKES_MIN, TAKES_MAX = 3, 6            # o primeiro longo tem 4 takes de uns 3 minutos
CAPITULOS_MIN, CAPITULOS_MAX = 2, 4    # por take: uns 3 capítulos de 1 minuto, como os 12 do longo do Isso Virou História
PALAVRAS_MIN, PALAVRAS_MAX = 1200, 2600  # uns 8 a 17 minutos de fala, a 150 palavras por minuto (o alvo: 12 minutos)

TAKE = re.compile(r"^###\s+Take\s+(\d+)\s*$", re.I)
CAPITULO = re.compile(r"^####\s+Cap[ií]tulo\s+(\d+)\s*[:\-–]\s*(.+?)\s*$", re.I)


@dataclass
class Capitulo:
    numero: int
    nome: str
    falas: list[str] = field(default_factory=list)


@dataclass
class Take:
    numero: int
    capitulos: list[Capitulo] = field(default_factory=list)

    @property
    def falas(self) -> list[str]:
        return [f for c in self.capitulos for f in c.falas]


def _secao_do_roteiro(texto: str) -> list[str]:
    """As linhas de "## Roteiro" até a próxima seção de nível 2 (ou o fim)."""
    linhas, dentro = [], False
    for linha in texto.splitlines():
        if re.match(r"^##\s+Roteiro\s*$", linha, re.I):
            dentro = True
            continue
        if dentro and re.match(r"^##\s+\S", linha) and not linha.startswith("###"):
            break
        if dentro:
            linhas.append(linha)
    return linhas


def dividir(texto: str) -> list[Take]:
    """Os takes e os capítulos do roteiro longo, na ordem em que aparecem."""
    resultado: list[Take] = []
    for linha in _secao_do_roteiro(texto):
        linha = linha.strip()
        if (m := TAKE.match(linha)):
            resultado.append(Take(int(m.group(1))))
        elif (m := CAPITULO.match(linha)):
            if not resultado:
                resultado.append(Take(1))
            resultado[-1].capitulos.append(Capitulo(int(m.group(1)), m.group(2)))
        elif linha and not linha.startswith("#") and resultado and resultado[-1].capitulos:
            resultado[-1].capitulos[-1].falas.append(linha)
    return resultado


def palavras(partes: list[Take]) -> int:
    return sum(len(re.findall(r"\w+", f)) for t in partes for f in t.falas)


def problemas(texto: str) -> list[str]:
    """O que falta na forma do roteiro longo para o painel fazer os takes (vazio: está certo)."""
    partes = dividir(texto)
    if not partes:
        return ["o roteiro não tem os takes: em \"## Roteiro\", cada take começa com \"### Take 1\", \"### Take 2\"…, e cada "
                "capítulo com \"#### Capítulo 1: nome\""]
    erros = []
    if not TAKES_MIN <= len(partes) <= TAKES_MAX:
        erros.append(f"o roteiro tem {len(partes)} takes: são de {TAKES_MIN} a {TAKES_MAX} (o ideal são 4, de uns 3 minutos)")
    if [t.numero for t in partes] != list(range(1, len(partes) + 1)):
        erros.append("os takes têm de vir numerados em sequência: Take 1, Take 2, Take 3…")
    for t in partes:
        if not CAPITULOS_MIN <= len(t.capitulos) <= CAPITULOS_MAX:
            erros.append(f"o Take {t.numero} tem {len(t.capitulos)} capítulo(s): cada take tem de {CAPITULOS_MIN} a "
                         f"{CAPITULOS_MAX} capítulos (uns 3, de 1 minuto)")
        for c in t.capitulos:
            if not c.falas:
                erros.append(f"o Capítulo {c.numero} ({c.nome}) está sem falas")
    numeros = [c.numero for t in partes for c in t.capitulos]
    if numeros != list(range(1, len(numeros) + 1)):
        erros.append("os capítulos têm de vir numerados em sequência no vídeo inteiro: Capítulo 1, 2, 3… (o Take 2 continua "
                     "de onde o Take 1 parou)")
    total = palavras(partes)
    if not PALAVRAS_MIN <= total <= PALAVRAS_MAX:
        erros.append(f"a fala tem {total} palavras (uns {round(total / 150)} minutos): o vídeo longo tem de "
                     f"{PALAVRAS_MIN} a {PALAVRAS_MAX} palavras, uns 8 a 17 minutos (o alvo é 12)")
    return erros
