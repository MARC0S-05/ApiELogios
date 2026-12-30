"""Interface comum para todos os canais de envio."""

from abc import ABC, abstractmethod


class CanalAdapter(ABC):
    nome: str

    @abstractmethod
    async def enviar(self, chat_id: str, texto: str) -> None:
        """Envia uma mensagem de texto para o destinatário do canal."""
