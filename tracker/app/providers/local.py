from typing import Any

from app import db
from app.domain import service


class LocalProvider:
    cancellation_key = "slot_id"
    supported_tools = frozenset({
        "whoami", "list_my_labs", "list_available_slots",
        "list_my_bookings", "book_slot", "cancel_booking",
    })

    def __init__(self, student_id: int):
        self.student_id = student_id

    async def subjects(self) -> list[str]:
        with db.session() as conn:
            return service.subjects(conn)

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        student_id = self.student_id
        with db.session() as conn:
            if name == "whoami":
                profile = service.student_profile(conn, student_id)
                if profile is None:
                    return {
                        "ok": False,
                        "code": "student_not_found",
                        "message": "Профиль студента не найден.",
                    }
                return {"ok": True, "student": profile, "subjects": service.subjects(conn)}

            if name == "list_my_labs":
                return {"ok": True, "labs": service.student_labs(conn, student_id)}

            if name == "list_available_slots":
                allowed = service.subjects(conn)
                subject = args.get("subject")
                if subject and subject.strip().lower() not in {s.lower() for s in allowed}:
                    return {
                        "ok": False,
                        "code": "unknown_subject",
                        "message": f"Дисциплины «{subject}» нет в расписании.",
                        "allowed_subjects": allowed,
                    }
                return {"ok": True, "slots": service.free_slots(conn, subject), "subjects": allowed}

            if name == "list_my_bookings":
                return {"ok": True, "bookings": service.my_bookings(conn, student_id)}

            if name == "book_slot":
                slot_id = args["slot_id"]
                return service.book_slot(conn, student_id, slot_id).to_dict()

            if name == "cancel_booking":
                slot_id = args["slot_id"]
                return service.cancel_booking(conn, student_id, slot_id).to_dict()

        return {"ok": False, "code": "unknown_tool", "message": f"Инструмента «{name}» не существует."}
