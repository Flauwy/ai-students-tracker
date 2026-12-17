from __future__ import annotations

import httpx

from ..config import settings


class ScheduleClient:
    def __init__(
        self,
        *,
        token: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.schedule_api_url,
            timeout=settings.schedule_timeout,
            headers={"Authorization": f"Bearer {token}"} if token else None,
            transport=transport,
        )

    async def __aenter__(self) -> ScheduleClient:
        await self._client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self._client.__aexit__(exc_type, exc_value, traceback)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def health_check(self) -> bool:
        try:
            response = await self._client.get("/health")
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            return False
        return isinstance(payload, dict) and payload.get("status") == "ok"
