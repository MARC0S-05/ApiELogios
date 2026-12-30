"""Esqueleto do adaptador WhatsApp — apenas documentado (Fase 7).

Use a API oficial da Meta (WhatsApp Cloud API). Mensagens iniciadas pelo bot
fora da janela de 24h exigem um template aprovado; não use bibliotecas não
oficiais (Baileys/whatsapp-web.js) no número pessoal. Veja WHATSAPP.md.
"""

from bot.adapters.base import CanalAdapter


class WhatsAppCloudAdapter(CanalAdapter):
    nome = "whatsapp"

    def __init__(self):
        raise NotImplementedError(
            "WhatsApp Cloud API requer credenciais da Meta e template aprovado; "
            "consulte WHATSAPP.md antes de implementar."
        )

    async def enviar(self, chat_id: str, texto: str) -> None:
        raise NotImplementedError
