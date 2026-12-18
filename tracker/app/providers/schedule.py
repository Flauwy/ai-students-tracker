from typing import Any

from app.domain.session import StudentSession
from app.integrations.schedule_client import ScheduleClient


class ScheduleProvider:
    supported_tools = frozenset({"whoami"})

    def __init__(self, session: StudentSession, client: ScheduleClient):
        self.session = session
        self.client = client
        self.student_id = session.student_id

    async def subjects(self) -> list[str]:
        return []

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if self.session.expired:
            return {"ok": False, "code": "session_expired", "message": "Сессия истекла. Войдите повторно."}
        if name == "whoami":
            return {
                "ok": True,
                "student": {
                    "full_name": self.session.full_name,
                    "role": self.session.role,
                    "discipline_id": self.session.discipline_id,
                },
            }
        return {"ok": False, "code": "unknown_tool", "message": "Инструмент недоступен."}
