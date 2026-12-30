"""Adaptador de e-mail via SMTP (sem logar senha)."""

import asyncio
import os
import smtplib
from email.message import EmailMessage

from bot.adapters.base import CanalAdapter


class EmailAdapter(CanalAdapter):
    nome = "email"

    def __init__(self):
        self.host = os.environ.get("SMTP_HOST", "").strip()
        try:
            self.port = int(os.environ.get("SMTP_PORT", "587").strip())
        except ValueError:
            self.port = 587
        self.user = os.environ.get("SMTP_USER", "").strip()
        self.password = os.environ.get("SMTP_PASS", "").strip()
        self.remetente = os.environ.get("EMAIL_FROM", "").strip() or self.user

    def configurado(self) -> bool:
        return bool(self.host and self.user and self.password and self.remetente)

    async def enviar(self, chat_id: str, texto: str) -> None:
        if not self.configurado():
            raise RuntimeError("SMTP não configurado (SMTP_HOST/USER/PASS)")
        mensagem = EmailMessage()
        mensagem["From"] = self.remetente
        mensagem["To"] = str(chat_id)
        mensagem["Subject"] = "BomplimentsAPI 💌"
        mensagem.set_content(texto)
        await asyncio.to_thread(self._enviar_sync, mensagem)

    def _enviar_sync(self, mensagem: EmailMessage) -> None:
        if self.port == 465:
            with smtplib.SMTP_SSL(self.host, self.port, timeout=10) as smtp:
                smtp.login(self.user, self.password)
                smtp.send_message(mensagem)
        else:
            with smtplib.SMTP(self.host, self.port, timeout=10) as smtp:
                smtp.starttls()
                smtp.login(self.user, self.password)
                smtp.send_message(mensagem)
