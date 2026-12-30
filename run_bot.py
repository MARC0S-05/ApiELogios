"""Entrada do bot Telegram do BomplimentsAPI."""

import logging
import sys

from dotenv import load_dotenv

from bot.bot import criar_aplicacao
from bot.config import ConfigInvalida, carregar_config

load_dotenv()
logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
log = logging.getLogger(__name__)


def main() -> None:
    try:
        config = carregar_config()
    except ConfigInvalida as exc:
        print(f"⚠️  {exc}")
        sys.exit(1)

    aplicacao = criar_aplicacao(config)
    log.info(
        "Bot iniciado | API=%s | horário=%s %s | chats autorizados=%d",
        config.api_base_url,
        config.daily_hour,
        config.daily_tz,
        len(config.allowed_chat_ids),
    )
    aplicacao.run_polling()


if __name__ == "__main__":
    main()
