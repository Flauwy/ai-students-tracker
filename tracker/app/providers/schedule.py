from typing import Any

from app.domain.session import StudentSession
from app.integrations.schedule_client import ScheduleClient


class ScheduleProvider:
    supported_tools = frozenset({"whoami", "list_disciplines", "list_rooms"})

    def __init__(self, session: StudentSession, client: ScheduleClient):
        self.session = session
        self.client = client
        self.student_id = session.student_id
        self.discipline_id = session.discipline_id
        self._disciplines: list[dict[str, Any]] | None = None

    async def disciplines(self) -> list[dict[str, Any]]:
        if self._disciplines is None:
            items = await self.client.get_disciplines()
            if self.session.discipline_id is not None:
                items = [d for d in items if d["id"] == self.session.discipline_id]
            self._disciplines = items
        return self._disciplines

    async def subjects(self) -> list[str]:
        return [d["name"] for d in await self.disciplines()]

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if self.session.expired:
            return {"ok": False, "code": "session_expired", "message": "Сессия истекла. Войдите повторно."}
        if name == "list_disciplines":
            return {"ok": True, "disciplines": await self.disciplines()}
        if name == "list_rooms":
            return {"ok": True, "rooms": await self.client.get_rooms()}
        if name == "whoami":
            return {
                "ok": True,
                "student": {
                    "full_name": self.session.full_name,
                    "role": self.session.role,
                    "discipline_id": self.discipline_id,
                },
            }
        return {"ok": False, "code": "unknown_tool", "message": "Инструмент недоступен."}
