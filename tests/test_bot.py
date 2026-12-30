import asyncio
from datetime import time
from zoneinfo import ZoneInfo

import httpx
import pytest

from bot.client import ApiClient, ApiIndisponivel
from bot.config import ConfigInvalida, carregar_config


def test_config_sem_token(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    with pytest.raises(ConfigInvalida, match="BOT_TOKEN"):
        carregar_config()


def test_config_token_placeholder(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "seu_token_do_botfather")
    with pytest.raises(ConfigInvalida, match="BOT_TOKEN"):
        carregar_config()


def test_config_valida(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123456789:AAF" + "x" * 20)
    monkeypatch.setenv("ALLOWED_CHAT_IDS", "10, 20")
    monkeypatch.setenv("DAILY_HOUR", "07:30")
    cfg = carregar_config()
    assert cfg.allowed_chat_ids == frozenset({10, 20})
    assert cfg.daily_hour == time(7, 30)
    assert cfg.daily_tz == ZoneInfo("America/Sao_Paulo")


def test_client_api_indisponivel():
    def handler(request):
        return httpx.Response(503, json={"erro": "indisponível"})

    client = ApiClient("http://localhost", timeout=1)
    client._http = httpx.AsyncClient(
        base_url="http://localhost", transport=httpx.MockTransport(handler)
    )
    async def executar():
        try:
            with pytest.raises(ApiIndisponivel):
                await client.pegar_aleatorio("1")
        finally:
            await client.aclose()

    asyncio.run(executar())


def test_persona_sem_chave_retorna_none(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from bot.persona import Persona

    persona = Persona(db_path=tmp_path / "ia.db")
    assert persona.personalizar("Você é Radiante", {}, 1, "42") is None


def test_persona_com_falha_de_rede_retorna_none(monkeypatch, tmp_path):
    import httpx

    from bot.persona import Persona

    monkeypatch.setenv("OPENAI_API_KEY", "teste")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:1/v1")

    class ClienteFalho:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def post(self, *_args, **_kwargs):
            raise httpx.ConnectError("falha")

    monkeypatch.setattr(httpx, "Client", lambda **_kwargs: ClienteFalho())
    persona = Persona(db_path=tmp_path / "ia.db")
    assert persona.personalizar("Você é Radiante", {}, 2, "42") is None


def test_email_adapter_sem_config(monkeypatch):
    from bot.adapters.email import EmailAdapter

    for chave in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "EMAIL_FROM"):
        monkeypatch.delenv(chave, raising=False)
    assert not EmailAdapter().configurado()


def test_telegram_adapter():
    import asyncio

    from bot.adapters.telegram import TelegramAdapter

    chamados = []

    class BotFalso:
        async def send_message(self, chat_id, text):
            chamados.append((chat_id, text))

    async def executar():
        await TelegramAdapter(BotFalso()).enviar("42", "💌 Oi")

    asyncio.run(executar())
    assert chamados == [(42, "💌 Oi")]
