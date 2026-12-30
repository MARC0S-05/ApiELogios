"""Configuração do bot via variáveis de ambiente (sem segredos no código)."""

import os
import re
from dataclasses import dataclass
from datetime import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TOKEN_TELEGRAM = re.compile(r"^\d+:[A-Za-z0-9_-]{10,}$")


class ConfigInvalida(ValueError):
    """Erro de configuração amigável para exibir ao usuário."""


@dataclass(frozen=True)
class Config:
    token: str
    allowed_chat_ids: frozenset[int]
    api_base_url: str
    daily_hour: time
    daily_tz: ZoneInfo


def carregar_config() -> Config:
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token or not TOKEN_TELEGRAM.match(token):
        raise ConfigInvalida(
            "BOT_TOKEN inválido ou ainda é o placeholder de .env.example. "
            "Gere o token com @BotFather (/newbot), preencha BOT_TOKEN no .env "
            "e execute: python run_bot.py"
        )

    ids_brutos = os.environ.get("ALLOWED_CHAT_IDS", "")
    allowed = set()
    for parte in ids_brutos.split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            allowed.add(int(parte))
        except ValueError as exc:
            raise ConfigInvalida(
                f"ALLOWED_CHAT_IDS contém valor inválido: {parte!r}"
            ) from exc

    horario = os.environ.get("DAILY_HOUR", "08:15").strip()
    try:
        hh, mm = (int(parte) for parte in horario.split(":"))
        daily_hour = time(hh, mm)
    except (ValueError, TypeError) as exc:
        raise ConfigInvalida("DAILY_HOUR deve estar no formato HH:MM") from exc

    nome_tz = os.environ.get("DAILY_TZ", "America/Sao_Paulo").strip()
    try:
        daily_tz = ZoneInfo(nome_tz)
    except (ZoneInfoNotFoundError, KeyError) as exc:
        raise ConfigInvalida(f"Fuso horário inválido em DAILY_TZ: {nome_tz}") from exc

    return Config(
        token=token,
        allowed_chat_ids=frozenset(allowed),
        api_base_url=os.environ.get("API_BASE_URL", "http://127.0.0.1:5000").rstrip("/"),
        daily_hour=daily_hour,
        daily_tz=daily_tz,
    )
