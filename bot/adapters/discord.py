"""Adaptador Discord (opcional: requer `pip install discord.py`).

Mantido fora das dependências padrão para não inflar o projeto.
"""

import os

from bot.adapters.base import CanalAdapter


class DiscordAdapter(CanalAdapter):
    nome = "discord"

    def __init__(self, token: str | None = None):
        try:
            import discord
        except ImportError as exc:
            raise RuntimeError(
                "Para usar o adaptador Discord, instale: pip install discord.py"
            ) from exc
        self._discord = discord
        self._client = discord.Client(intents=discord.Intents.default())
        self._token = (token or os.environ.get("DISCORD_TOKEN", "")).strip()

    async def enviar(self, chat_id: str, texto: str) -> None:
        if not self._token:
            raise RuntimeError("DISCORD_TOKEN não configurado")
        await self._client.login(self._token)
        try:
            canal = await self._client.fetch_channel(int(chat_id))
            await canal.send(texto)
        finally:
            await self._client.close()
