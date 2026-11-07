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
CREATE TABLE IF NOT EXISTS nicho (
    id        INTEGER PRIMARY KEY,
    perfil_id INTEGER NOT NULL REFERENCES perfil(id),
    nome      TEXT NOT NULL,
    pasta     TEXT NOT NULL UNIQUE,
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS canal (
    id           INTEGER PRIMARY KEY,
    nicho_id     INTEGER NOT NULL REFERENCES nicho(id),
    numero       INTEGER NOT NULL,
    nome         TEXT NOT NULL,
    pasta        TEXT NOT NULL UNIQUE,
    canal_modelo TEXT NOT NULL,
    formato      TEXT NOT NULL,
    estilo       TEXT NOT NULL,
    voz_id       TEXT NOT NULL,
    voz_nome     TEXT NOT NULL,
    criado_em    TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Banco:
    def __init__(self, pasta_dados: Path):
        pasta_dados.mkdir(parents=True, exist_ok=True)
        self.arquivo = pasta_dados / "tavares.db"
        with self.conexao() as con:
            con.executescript(ESQUEMA)

    @contextmanager
    def conexao(self):
        """Uma conexão por operação. Grava no fim; se der erro no meio, desfaz tudo."""
        con = sqlite3.connect(self.arquivo)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        finally:
            con.close()
