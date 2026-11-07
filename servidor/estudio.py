"""Pastas do estúdio: o único lugar do painel que cria pastas. Nunca apaga nem sobrescreve."""
import json
import re
from datetime import datetime
from pathlib import Path

from servidor.nomes import nome_de_pasta

NUMERADA = re.compile(r"^(\d{1,4}) - ")


class PastaJaExiste(Exception):
    pass


def normalizar(caminho: str | Path) -> Path:
    """Caminho completo, sem '..' nem atalhos: é assim que ele fica gravado."""
    return Path(caminho).expanduser().resolve()


def preparar_estudio(pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)


def proximo_numero(base: Path) -> int:
    """O maior número de pasta 'NN - nome' que já existe, mais um (conta pastas criadas à mão)."""
    if not base.exists():
        return 1
    numeros = [int(m.group(1)) for p in base.iterdir() if p.is_dir() and (m := NUMERADA.match(p.name))]
    return max(numeros, default=0) + 1


def pasta_livre(base: Path, nome: str) -> Path:
    pasta = base / nome_de_pasta(nome)
    if pasta.exists():
        raise PastaJaExiste(pasta)
    return pasta


def pasta_numerada_livre(base: Path, nome: str) -> tuple[int, Path]:
    numero = proximo_numero(base)
    return numero, pasta_livre(base, f"{numero:02d} - {nome_de_pasta(nome)}")


def criar_com_manifesto(pasta: Path, arquivo: str, dados: dict) -> None:
    pasta.mkdir(parents=True)
    dados = {**dados, "criado_em": datetime.now().isoformat(timespec="seconds")}
    (pasta / arquivo).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dentro_de(caminho: Path, bases: list[Path]) -> bool:
    """O caminho é uma das bases ou fica dentro de uma delas."""
    alvo = normalizar(caminho)
    return any(alvo == b or b in alvo.parents for b in map(normalizar, bases))


def se_sobrepoem(a: Path, b: Path) -> bool:
    """Uma pasta é a outra ou fica dentro dela (dois perfis não podem dividir pasta)."""
    a, b = normalizar(a), normalizar(b)
    return a == b or a in b.parents or b in a.parents
