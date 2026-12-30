"""Configurações por ambiente, lidas de variáveis de ambiente."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    TESTING = False
    DATABASE_PATH = "instance/elogios.db"
    API_SOMENTE_LEITURA = False
    RATE_LIMIT_MAX = 60
    RATE_LIMIT_WINDOW = 60

    def __init__(self, database_path: str | Path | None = None):
        if database_path is not None:
            self.DATABASE_PATH = str(database_path)


class Development(Config):
    pass


class Testing(Config):
    TESTING = True


class Production(Config):
    pass


CONFIGS = {
    "development": Development,
    "testing": Testing,
    "production": Production,
}


def obter_config(
    nome: str | None = None, database_path: str | Path | None = None
) -> Config:
    chave = (nome or os.environ.get("FLASK_CONFIG", "development")).lower()
    classe = CONFIGS.get(chave)
    if classe is None:
        raise ValueError(f"Configuração desconhecida: {chave!r}")
    config = classe(database_path=database_path)
    if database_path is None and "DATABASE_PATH" in os.environ:
        config.DATABASE_PATH = os.environ["DATABASE_PATH"]

    config.API_SOMENTE_LEITURA = os.environ.get(
        "API_SOMENTE_LEITURA", "0"
    ).strip().lower() in {"1", "true", "yes", "on"}

    try:
        config.RATE_LIMIT_MAX = max(1, int(os.environ.get("RATE_LIMIT_MAX", "60")))
        config.RATE_LIMIT_WINDOW = max(
            1, int(os.environ.get("RATE_LIMIT_WINDOW", "60"))
        )
    except ValueError as exc:
        raise ValueError("RATE_LIMIT_MAX e RATE_LIMIT_WINDOW devem ser inteiros") from exc

    return config
