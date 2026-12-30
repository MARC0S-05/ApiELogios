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


def test_config_valida(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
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
