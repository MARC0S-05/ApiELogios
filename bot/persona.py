"""Personalização opcional de elogios com LLM e fallback seguro.

Regra de ouro: ausência de chave, erro de rede ou limite atingido
sempre retorna None (o bot envia o texto original).
"""

import json
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
FATOS_PATH = BASE_DIR / "data" / "fatos.json"
LIMITE_DIARIO = 20
TIMEOUT_SEG = 8

SYSTEM_PROMPT = (
    "Você reescreve um elogio curto e carinhoso para a namorada, em PT-BR, "
    "mantendo a ideia original, usando apenas os fatos fornecidos; "
    "nunca invente datas, pessoas ou acontecimentos; "
    "resposta com no máximo 2 linhas, sem citações."
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS reescritas (
    elogio_id INTEGER NOT NULL,
    chat_id TEXT NOT NULL,
    texto TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (elogio_id, chat_id)
);

CREATE TABLE IF NOT EXISTS ia_uso (
    dia TEXT PRIMARY KEY,
    chamadas INTEGER NOT NULL DEFAULT 0
);
"""


def carregar_fatos(caminho: Path = FATOS_PATH) -> dict:
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log.warning("Arquivo de fatos ausente ou inválido: %s", caminho)
        return {}


class Persona:
    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(
            db_path or os.environ.get("DATABASE_PATH", "instance/elogios.db")
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        self.base_url = os.environ.get(
            "OPENAI_BASE_URL", "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        self.fatos = carregar_fatos()
        with self._conectar() as conn:
            conn.executescript(SCHEMA)

    def _conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _hoje(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def _cache(self, conn: sqlite3.Connection, elogio_id: int, chat_id: str) -> str | None:
        row = conn.execute(
            """
            SELECT texto FROM reescritas
            WHERE elogio_id = ? AND chat_id = ? AND date(criado_em) = date('now', 'localtime')
            """,
            (elogio_id, str(chat_id)),
        ).fetchone()
        return row[0] if row else None

    def _pode_chamar(self, conn: sqlite3.Connection) -> bool:
        dia = self._hoje()
        conn.execute(
            "INSERT OR IGNORE INTO ia_uso (dia, chamadas) VALUES (?, 0)", (dia,)
        )
        usadas = conn.execute(
            "SELECT chamadas FROM ia_uso WHERE dia = ?", (dia,)
        ).fetchone()[0]
        return usadas < LIMITE_DIARIO

    def _registrar_chamada(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "UPDATE ia_uso SET chamadas = chamadas + 1 WHERE dia = ?", (self._hoje(),)
        )
        conn.commit()

    def personalizar(
        self, mensagem: str, contexto: dict, elogio_id: int, chat_id: str
    ) -> str | None:
        if not self.api_key:
            return None

        with self._conectar() as conn:
            em_cache = self._cache(conn, elogio_id, chat_id)
            if em_cache:
                return em_cache
            if not self._pode_chamar(conn):
                log.warning("Limite diário de %d chamadas de IA atingido", LIMITE_DIARIO)
                return None

        contexto_texto = json.dumps(self.fatos, ensure_ascii=False)
        try:
            with httpx.Client(timeout=TIMEOUT_SEG) as http:
                resposta = http.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "temperature": 0.3,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": (
                                    f"Fatos disponíveis: {contexto_texto}\n"
                                    f"Contexto do chat: {json.dumps(contexto, ensure_ascii=False)}\n"
                                    f"Elogio: {mensagem}"
                                ),
                            },
                        ],
                    },
                )
                resposta.raise_for_status()
                dados = resposta.json()
                texto = dados["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            log.warning("Falha na IA, usando texto original: %s", exc)
            return None

        if not texto:
            return None

        with self._conectar() as conn:
            self._registrar_chamada(conn)
            conn.execute(
                """
                INSERT INTO reescritas (elogio_id, chat_id, texto)
                VALUES (?, ?, ?)
                ON CONFLICT(elogio_id, chat_id) DO UPDATE SET
                    texto = excluded.texto,
                    criado_em = datetime('now', 'localtime')
                """,
                (elogio_id, str(chat_id), texto),
            )
            conn.commit()
        return texto
