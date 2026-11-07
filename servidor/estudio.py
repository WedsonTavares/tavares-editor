"""Pastas do estúdio: o único lugar do painel que cria pastas. Nunca apaga nem sobrescreve."""
import json
import re
import shutil
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from servidor.nomes import nome_de_pasta

NUMERADA = re.compile(r"^(\d{2,3}) - ")  # "01 - nome" até "999 - nome"; "1914 - Notas" feita à mão não conta
LIMITE_CAMINHO = 240  # o Windows começa a falhar perto de 260
_TRAVA = threading.Lock()  # numerar e criar pasta é uma coisa só: dois cliques não pegam o mesmo número


class PastaJaExiste(Exception):
    def __init__(self, pasta: Path):
        super().__init__(str(pasta))
        self.pasta = pasta


class CaminhoLongo(Exception):
    pass


class FalhaNoDisco(Exception):
    pass


@contextmanager
def uma_criacao_por_vez():
    with _TRAVA:
        yield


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
    if len(str(pasta)) > LIMITE_CAMINHO - 20:  # folga para os arquivos de dentro
        raise CaminhoLongo(pasta)
    return pasta


def pasta_numerada_livre(base: Path, nome: str) -> tuple[int, Path]:
    numero = proximo_numero(base)
    return numero, pasta_livre(base, f"{numero:02d} - {nome_de_pasta(nome)}")


def criar_com_manifesto(pasta: Path, arquivo: str, dados: dict, depois=None) -> None:
    """Cria a pasta com o manifesto (e o que `depois` gravar). Se o disco falhar no meio, desfaz a pasta
    que acabou de criar, para não sobrar pasta sem registro no banco."""
    try:
        pasta.mkdir(parents=True)
    except OSError as e:
        raise FalhaNoDisco(e.strerror or str(e)) from e
    try:
        dados = {**dados, "criado_em": datetime.now().isoformat(timespec="seconds")}
        (pasta / arquivo).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if depois:
            depois(pasta)
    except OSError as e:
        shutil.rmtree(pasta, ignore_errors=True)  # só a pasta criada agora, ainda vazia de conteúdo seu
        raise FalhaNoDisco(e.strerror or str(e)) from e


def dentro_de(caminho: Path, bases: list[Path]) -> bool:
    """O caminho é uma das bases ou fica dentro de uma delas."""
    alvo = normalizar(caminho)
    return any(alvo == b or b in alvo.parents for b in map(normalizar, bases))


def se_sobrepoem(a: Path, b: Path) -> bool:
    """Uma pasta é a outra ou fica dentro dela (dois perfis não podem dividir pasta)."""
    a, b = normalizar(a), normalizar(b)
    return a == b or a in b.parents or b in a.parents
