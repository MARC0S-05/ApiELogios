import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "instance/elogios.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS elogios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mensagem TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL DEFAULT 'geral',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS enviados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    elogio_id INTEGER NOT NULL REFERENCES elogios(id),
    chat_id TEXT NOT NULL DEFAULT 'geral',
    canal TEXT NOT NULL DEFAULT 'web',
    enviado_em TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS curtidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    elogio_id INTEGER NOT NULL REFERENCES elogios(id),
    chat_id TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (elogio_id, chat_id)
);
"""

# Índices idempotentes — criados uma vez; não afetam performance de escrita.
INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_elogios_categoria ON elogios(categoria);
CREATE INDEX IF NOT EXISTS idx_enviados_par ON enviados(chat_id, canal, elogio_id);
CREATE INDEX IF NOT EXISTS idx_curtidas_par ON curtidas(chat_id, elogio_id);
"""


def caminho_db() -> Path:
    return Path(os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)).expanduser()


def conectar(caminho: str | Path | None = None) -> sqlite3.Connection:
    path = Path(caminho) if caminho is not None else caminho_db()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def criar_tabelas(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.executescript(INDEX_SQL)

    try:
        from . import dados
    except ImportError:
        import dados

    dados.seed(conn)
