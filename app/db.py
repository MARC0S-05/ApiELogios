import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

DEFAULT_DB_PATH = "instance/elogios.db"
BUSY_TIMEOUT_MS = 30_000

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
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_MS / 1000)
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def _lock_inicializacao(caminho: Path):
    """Trava exclusiva entre processos para criar tabelas, índices e seed.

    Sem ela, múltiplos workers do gunicorn inicializando ao mesmo tempo disputam
    a mudança para WAL e a inserção do seed (`database is locked` / UNIQUE).
    """
    if fcntl is None or not str(caminho):
        yield
        return

    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho.with_name(caminho.name + ".init.lock"), "a+") as arquivo:
        fcntl.flock(arquivo, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(arquivo, fcntl.LOCK_UN)


def _habilitar_wal(conn: sqlite3.Connection) -> None:
    """Ativa WAL (persistente no arquivo) com retentativa se houver lock momentâneo."""
    for tentativa in range(10):
        try:
            if str(conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower() == "wal":
                return
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc).lower() or tentativa == 9:
                raise
        time.sleep(0.05 * (tentativa + 1))


def criar_tabelas(conn: sqlite3.Connection) -> None:
    caminho = Path(conn.execute("PRAGMA database_list").fetchone()[2] or "")
    with _lock_inicializacao(caminho):
        _habilitar_wal(conn)
        conn.executescript(SCHEMA)
        conn.executescript(INDEX_SQL)

        from . import dados

        dados.seed(conn)
