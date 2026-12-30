"""Compatibilidade: conexão e schema agora vivem em app/db.py."""

from app.db import DEFAULT_DB_PATH, SCHEMA, caminho_db, conectar, criar_tabelas

__all__ = ["DEFAULT_DB_PATH", "SCHEMA", "caminho_db", "conectar", "criar_tabelas"]
