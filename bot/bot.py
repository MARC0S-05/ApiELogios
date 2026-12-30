"""Comandos, curtidas e agendamento diário do bot Telegram."""

import logging
import time as tempo

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageReactionHandler,
)

from bot.client import ApiClient, ApiIndisponivel
from bot.config import Config
from bot.persona import Persona

log = logging.getLogger(__name__)

INTERVALO_COMANDOS_SEG = 10
FALLBACK_API = "Estou sem conexão com a API agora, mas já já te mando 💛"


class ServicoBot:
    def __init__(
        self, config: Config, client: ApiClient, persona: Persona | None = None
    ):
        self.config = config
        self.client = client
        self.persona = persona
        self.ultimo_comando: dict[int, float] = {}
        self.ultimo_elogio: dict[int, int] = {}

    def autorizado(self, chat_id: int) -> bool:
        return chat_id in self.config.allowed_chat_ids

    def _rate_limited(self, chat_id: int) -> bool:
        agora = tempo.monotonic()
        ultimo = self.ultimo_comando.get(chat_id, 0)
        self.ultimo_comando[chat_id] = agora
        return agora - ultimo < INTERVALO_COMANDOS_SEG

    async def start(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        if not self.autorizado(chat_id):
            log.info("Acesso não autorizado: chat_id=%s", chat_id)
            await update.message.reply_text(
                "Oi! 💌 Este espaço é especial e ainda estou liberando os convites."
            )
            return
        await update.message.reply_text(
            "Oi, amor! 💌 Eu mando um elogio todo dia e também quando você pedir.\n\n"
            "Comandos:\n"
            "/hoje ou /surpresa — um elogio agora\n"
            "/mais — outro elogio diferente\n"
            "/curtir [nº] — guardar um elogio\n"
            "/ajuda — ver esta lista"
        )

    async def ajuda(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        if not self.autorizado(chat_id):
            log.info("Acesso não autorizado (/ajuda): chat_id=%s", chat_id)
            return
        await update.message.reply_text(
            "💌 /hoje e /surpresa: elogio aleatório\n"
            "✨ /mais: próximo elogio\n"
            "❤️ /curtir [nº] ou reagir com ❤️: registrar que gostou\n"
            "❓ /ajuda: comandos disponíveis"
        )

    async def curtir(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        if not self.autorizado(chat_id):
            return
        if self._rate_limited(chat_id):
            await update.message.reply_text("Calma aí, amor... espera um minutinho 💛")
            return

        elogio_id = None
        if context.args:
            try:
                elogio_id = int(context.args[0])
            except ValueError:
                await update.message.reply_text("Use /curtir <número do elogio>.")
                return
        else:
            elogio_id = self.ultimo_elogio.get(chat_id)

        if elogio_id is None:
            await update.message.reply_text(
                "Peça um elogio primeiro e depois reaja com ❤️ ou use /curtir <nº>."
            )
            return
        await self._registrar_curtida(update, chat_id, elogio_id)

    async def reacao(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        reacoes = update.message_reaction.reaction
        if not any(getattr(r, "emoji", None) == "❤️" for r in reacoes):
            return
        chat_id = update.effective_chat.id
        if not self.autorizado(chat_id):
            return
        elogio_id = self.ultimo_elogio.get(chat_id)
        if elogio_id:
            await self._registrar_curtida(update, chat_id, elogio_id)

    async def _registrar_curtida(self, update, chat_id: int, elogio_id: int) -> None:
        try:
            await self.client.registrar_curtida(elogio_id, chat_id)
            log.info("Curtida registrada: chat_id=%s elogio_id=%s", chat_id, elogio_id)
            await update.message.reply_text("❤️ Guardado entre seus preferidos!")
        except ApiIndisponivel as exc:
            log.warning("Falha ao registrar curtida: %s", exc)
            await update.message.reply_text("Não consegui guardar agora, tenta de novo 💛")

    async def enviar_elogio(
        self, update: Update, _context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        chat_id = update.effective_chat.id
        if not self.autorizado(chat_id):
            log.info("Acesso não autorizado (/hoje): chat_id=%s", chat_id)
            return
        if self._rate_limited(chat_id):
            await update.message.reply_text("Calma aí, amor... espera um minutinho 💛")
            return
        texto = await self._buscar_texto(chat_id)
        await update.message.reply_text(texto)

    async def _buscar_texto(self, chat_id: int) -> str:
        try:
            item = await self.client.pegar_aleatorio(str(chat_id), canal="telegram")
        except (ApiIndisponivel, KeyError, TypeError) as exc:
            log.warning("Fallback para chat_id=%s: %s", chat_id, exc)
            return FALLBACK_API

        self.ultimo_elogio[chat_id] = item["id"]
        mensagem = item["mensagem"]
        if self.persona:
            personalizada = self.persona.personalizar(
                mensagem,
                {"chat_id": str(chat_id), "canal": "telegram"},
                item["id"],
                chat_id,
            )
            if personalizada:
                log.info("IA aplicada: chat_id=%s elogio_id=%s", chat_id, item["id"])
                mensagem = personalizada
            else:
                log.info(
                    "Fallback para texto original: chat_id=%s elogio_id=%s",
                    chat_id,
                    item["id"],
                )
        log.info("Elogio enviado: chat_id=%s elogio_id=%s", chat_id, item["id"])
        return f"💌 {mensagem}"

    async def job_diario(self, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self.config.allowed_chat_ids:
            log.info("Job diário sem chats autorizados; nada a enviar.")
            return
        for chat_id in self.config.allowed_chat_ids:
            try:
                texto = await self._buscar_texto(chat_id)
                await context.bot.send_message(chat_id=chat_id, text=texto)
            except Exception:
                log.exception("Falha no envio diário para chat_id=%s", chat_id)


def criar_aplicacao(
    config: Config,
    client: ApiClient | None = None,
    persona: Persona | None = None,
) -> Application:
    client = client or ApiClient(config.api_base_url)
    if persona is None and config.token:
        persona = Persona()
    servico = ServicoBot(config, client, persona)

    async def fechar(_application):
        await client.aclose()

    application = (
        Application.builder().token(config.token).post_shutdown(fechar).build()
    )
    application.bot_data["servico"] = servico
    application.bot_data["client"] = client

    application.add_handler(CommandHandler("start", servico.start))
    application.add_handler(CommandHandler("ajuda", servico.ajuda))
    application.add_handler(CommandHandler("curtir", servico.curtir))
    application.add_handler(MessageReactionHandler(servico.reacao))
    for comando in ("hoje", "surpresa", "mais"):
        application.add_handler(CommandHandler(comando, servico.enviar_elogio))

    application.job_queue.scheduler.timezone = config.daily_tz
    application.job_queue.run_daily(
        servico.job_diario,
        time=config.daily_hour,
        days=tuple(range(7)),
        name="elogio-diario",
    )

    return application
