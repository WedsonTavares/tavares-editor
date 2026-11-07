"""Banco SQLite do painel, na pasta de dados (nunca no repositório nem no estúdio)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS perfil (
    id            INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL,
    chave         TEXT NOT NULL UNIQUE,  -- nome sem espaços nas pontas e sem diferença de maiúsculas
    pasta_estudio TEXT NOT NULL,
    criado_em     TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Banco:
    def __init__(self, pasta_dados: Path):
        pasta_dados.mkdir(parents=True, exist_ok=True)
        self.arquivo = pasta_dados / "tavares.db"
        with self.conexao() as c:
            c.executescript(ESQUEMA)

    @contextmanager
    def conexao(self):
        c = sqlite3.connect(self.arquivo)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()
