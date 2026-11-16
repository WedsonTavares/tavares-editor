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
    adotada   INTEGER NOT NULL DEFAULT 0,  -- 1: a pasta já era sua antes do painel (nunca vai para a Lixeira)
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
    voz_idioma   TEXT,
    youtube_link     TEXT,           -- o canal no YouTube (tarefa 11): para ler os números de todos os vídeos
    youtube_canal_id TEXT,
    youtube_uploads  TEXT,
    criado_em    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS video (
    id        INTEGER PRIMARY KEY,
    canal_id  INTEGER NOT NULL REFERENCES canal(id),
    numero    INTEGER NOT NULL,
    titulo    TEXT NOT NULL,
    pasta     TEXT NOT NULL UNIQUE,
    jeito     TEXT NOT NULL DEFAULT 'pauta',  -- 'pauta' ou 'material'
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS etapa (
    id            INTEGER PRIMARY KEY,
    alvo_tipo     TEXT NOT NULL,     -- 'nicho', 'canal' ou 'video'
    alvo_id       INTEGER NOT NULL,
    numero        INTEGER NOT NULL,
    chave         TEXT NOT NULL,
    nome          TEXT NOT NULL,
    estado        TEXT NOT NULL,
    comentario    TEXT,              -- o porquê da última reprovação, que vai no próximo pedido
    mensagem      TEXT,              -- o erro da última tentativa, em português
    sessao        TEXT,              -- sessão do Claude, para retomar
    retomar       INTEGER NOT NULL DEFAULT 0,  -- 1: continuar a sessão com as respostas às perguntas
    versao        INTEGER NOT NULL DEFAULT 0,
    atualizada_em TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (alvo_tipo, alvo_id, numero)
);
CREATE TABLE IF NOT EXISTS pesquisa (       -- a pesquisa dos nichos aquecidos (tarefa 12)
    id           INTEGER PRIMARY KEY,
    perfil_id    INTEGER NOT NULL REFERENCES perfil(id),
    nicho_id     INTEGER REFERENCES nicho(id),  -- a pesquisa de um nicho; vazio: a pesquisa geral do estúdio
    tema         TEXT NOT NULL DEFAULT '',  -- vazio: pesquisa geral
    pasta        TEXT NOT NULL,
    estado       TEXT NOT NULL,              -- rodando, concluida ou falhou
    mensagem     TEXT,
    criada_em    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS item_fila (
    id           INTEGER PRIMARY KEY,
    perfil_id    INTEGER NOT NULL REFERENCES perfil(id),
    etapa_id     INTEGER NOT NULL REFERENCES etapa(id),
    estado       TEXT NOT NULL,      -- 'na_fila', 'rodando', 'concluido', 'falhou', 'removido'
    log          TEXT,
    criado_em    TEXT NOT NULL DEFAULT (datetime('now')),
    terminado_em TEXT
);
CREATE TABLE IF NOT EXISTS conta_claude (
    id            INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL,
    pasta         TEXT NOT NULL UNIQUE,   -- CLAUDE_CONFIG_DIR da conta, na pasta de dados
    ordem         INTEGER NOT NULL,
    bloqueada_ate TEXT,                   -- no limite de uso até este horário
    ultimo_aviso  TEXT
);
CREATE TABLE IF NOT EXISTS ordem_conta (
    perfil_id INTEGER NOT NULL REFERENCES perfil(id),
    conta_id  INTEGER NOT NULL REFERENCES conta_claude(id),
    posicao   INTEGER NOT NULL,
    PRIMARY KEY (perfil_id, conta_id)
);
CREATE TABLE IF NOT EXISTS ajuste (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
"""


class Conexao(sqlite3.Connection):
    """Conexão que guarda o que fazer depois de gravar (avisar a tela, acordar a fila)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.depois_de_gravar: list = []


CANAL_DO_MAP_EXTRA = "UCWposIAGHtUgYGr7cTgX3vg"  # @MapExtraa, o canal modelo do Roma em Mapas


# o formato de um vídeo: o próprio (o corte vertical filho de um canal Longo, tarefa 24) ou o do canal. Para SELECTs com
# o vídeo como "v" e o canal como "c".
FORMATO_DO_VIDEO = "COALESCE(v.formato_proprio, c.formato)"


class Banco:
    def __init__(self, pasta_dados: Path):
        pasta_dados.mkdir(parents=True, exist_ok=True)
        self.arquivo = pasta_dados / "tavares.db"
        with self.conexao() as con:
            con.executescript(ESQUEMA)
            self._migrar(con)

    @staticmethod
    def _migrar(con) -> None:
        """Colunas que entraram depois: acrescenta no banco que já existia, sem perder nada."""
        novas = {"canal": [("voz_idioma", "TEXT"), ("youtube_link", "TEXT"), ("youtube_canal_id", "TEXT"), ("youtube_uploads", "TEXT"),
                           ("tipo_imagem", "TEXT"),  # tarefa 14: pintura, gravura ou foto (a trava do documentário)
                           ("tema_mapa", "TEXT"),    # tarefa 53: pergaminho (o padrão) ou satélite
                           ("duracao_short", "INTEGER"),  # tarefa 58: 60 (o padrão) ou 90 segundos
                           ("historia", "INTEGER"),  # tarefa 115: o modo história do Atlas 2.0 (o molde do Isso Virou História)
                           # tarefa 119: o canal irmão em inglês ("en"; vazio: o português de sempre) e o canal brasileiro dele
                           ("idioma", "TEXT"), ("irmao_id", "INTEGER")],
                 "etapa": [("retomar", "INTEGER NOT NULL DEFAULT 0")], "pesquisa": [("nicho_id", "INTEGER")],
                 "nicho": [("adotada", "INTEGER NOT NULL DEFAULT 0")],
                 # tarefa 24: o corte vertical filho e a versão de gancho. O filho vertical de um Longo tem formato próprio.
                 "video": [("formato_proprio", "TEXT"), ("pai_id", "INTEGER"), ("relacao", "TEXT"), ("variante", "TEXT"),
                           # 12/11, pedido do Wedson: o visual e a duração escolhidos só para este vídeo (vazio: os do canal)
                           ("tema_proprio", "TEXT"), ("duracao_propria", "INTEGER")]}
        for tabela, colunas in novas.items():
            existentes = {linha["name"] for linha in con.execute(f"PRAGMA table_info({tabela})")}
            for nome, tipo in colunas:
                if nome not in existentes:
                    con.execute(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}")
        # 08/11: a migração do Roma em Mapas ligou o canal ao Map Extra (o canal modelo), achando que era o do Wedson.
        # Ligado a ele, o placar leria os vídeos do canal gringo; o canal dele entra de novo pelo Placar.
        con.execute("UPDATE canal SET youtube_link = NULL, youtube_canal_id = NULL, youtube_uploads = NULL"
                    " WHERE youtube_canal_id = ?", (CANAL_DO_MAP_EXTRA,))

    @contextmanager
    def conexao(self):
        """Uma conexão por operação. Grava no fim; se der erro no meio, desfaz tudo."""
        con = sqlite3.connect(self.arquivo, timeout=15, factory=Conexao)  # a fila grava de outra linha de execução
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        finally:
            con.close()
        for acao in con.depois_de_gravar:  # só depois de gravado: quem for avisado já lê o estado novo
            acao()
