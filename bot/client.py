"""Cliente HTTP assíncrono para consumir a API Flask do BomplimentsAPI."""

import httpx


class ApiIndisponivel(Exception):
    """A API não respondeu ou retornou erro."""


class ApiClient:
    def __init__(self, base_url: str, timeout: float = 8.0):
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/"), timeout=timeout
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        await self.aclose()

    async def _get(self, caminho: str, params: dict | None = None) -> dict:
        try:
            resposta = await self._http.get(caminho, params=params)
            resposta.raise_for_status()
            dados = resposta.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ApiIndisponivel(f"Falha ao consultar API: {exc}") from exc
        if not isinstance(dados, dict):
            raise ApiIndisponivel("Resposta inesperada da API")
        return dados

    async def pegar_aleatorio(self, chat_id: str, canal: str = "telegram") -> dict:
        return await self._get(
            "/elogios/aleatorio", {"chat_id": str(chat_id), "canal": canal}
        )

    async def pegar(self, id: int) -> dict:
        return await self._get(f"/elogios/{id}")

    async def listar(self, **params) -> dict:
        return await self._get("/elogios", params or None)

    async def registrar_curtida(self, elogio_id: int, chat_id: str) -> dict:
        try:
            resposta = await self._http.post(
                "/curtidas", json={"elogio_id": elogio_id, "chat_id": str(chat_id)}
            )
            resposta.raise_for_status()
            return resposta.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ApiIndisponivel(f"Falha ao registrar curtida: {exc}") from exc
