"""Registro de adaptadores de canal do BomplimentsAPI."""

from bot.adapters.base import CanalAdapter
from bot.adapters.email import EmailAdapter
from bot.adapters.telegram import TelegramAdapter

ADAPTADORES: dict[str, type[CanalAdapter]] = {
    "telegram": TelegramAdapter,
    "email": EmailAdapter,
}

__all__ = ["ADAPTADORES", "CanalAdapter", "EmailAdapter", "TelegramAdapter"]
