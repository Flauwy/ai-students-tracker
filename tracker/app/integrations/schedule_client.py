from __future__ import annotations

from typing import Any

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
            trust_env=False,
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

    async def get_disciplines(self) -> list[dict[str, Any]]:
        return await self._get_list("/api/disciplines")

    async def get_rooms(self) -> list[dict[str, Any]]:
        return await self._get_list("/api/rooms")

    async def get_slots(
        self, discipline_id: int, *, date_from: str | None = None, date_to: str | None = None
    ) -> list[dict[str, Any]]:
        params = {"discipline_id": str(discipline_id)}
        if date_from:
            params["date_from"] = date_from
        if date_to:
            params["date_to"] = date_to
        return await self._get_list("/api/slots", params)

    async def get_my_bookings(self) -> list[dict[str, Any]]:
        return await self._get_list("/api/bookings/my")

    async def book_slot(self, slot_id: int, discipline_id: int) -> dict[str, Any]:
        response = await self._client.post(
            "/api/bookings", json={"slot_id": slot_id, "discipline_id": discipline_id}
        )
        response.raise_for_status()
        return response.json()

    async def cancel_booking(self, booking_id: int) -> None:
        response = await self._client.delete(f"/api/bookings/{booking_id}")
        response.raise_for_status()

    async def _get_list(self, path: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        response = await self._client.get(path, params=params)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
            raise ValueError(f"Expected a JSON array of objects from {path}")
        return payload
