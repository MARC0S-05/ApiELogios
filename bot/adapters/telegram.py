"""Adaptador Telegram sobre a instância do bot do python-telegram-bot."""

from bot.adapters.base import CanalAdapter


class TelegramAdapter(CanalAdapter):
    nome = "telegram"

    def __init__(self, bot):
        self._bot = bot

    async def enviar(self, chat_id: str, texto: str) -> None:
        await self._bot.send_message(chat_id=int(chat_id), text=texto)
