from __future__ import annotations

from typing import Any

from app import db
from app.domain import service


def schemas(subjects: list[str]) -> list[dict[str, Any]]:
    subject_property: dict[str, Any] = {
        "type": "string",
        "description": "Название дисциплины (необязательно). Только из списка допустимых значений.",
    }
    if subjects:
        subject_property["enum"] = subjects

    return [
        {
            "type": "function",
            "function": {
                "name": "whoami",
                "description": "Кто я: ФИО, группа и список дисциплин, по которым есть лабораторные.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_my_labs",
                "description": "Мои лабораторные работы: дисциплина, название, дедлайн, статус сдачи и оценка.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_available_slots",
                "description": "Свободные слоты на сдачу. Можно отфильтровать по дисциплине.",
                "parameters": {
                    "type": "object",
                    "properties": {"subject": subject_property},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_my_bookings",
                "description": "На какие слоты я уже записан.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "book_slot",
                "description": "Записаться на слот сдачи по его slot_id из списка свободных слотов.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "slot_id": {
                            "type": "integer",
                            "description": "Номер слота из списка свободных слотов",
                        }
                    },
                    "required": ["slot_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "cancel_booking",
                "description": "Отменить свою запись на слот по его slot_id.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "slot_id": {
                            "type": "integer",
                            "description": "Номер слота, на который я записан",
                        }
                    },
                    "required": ["slot_id"],
                },
            },
        },
    ]


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def _bad_args(message: str) -> dict[str, Any]:
    return {"ok": False, "code": "bad_arguments", "message": message}


def call_tool(name: str, arguments: dict[str, Any] | None, *, student_id: int) -> dict[str, Any]:
    args = dict(arguments or {})
    args.pop("student_id", None)
    args.pop("student", None)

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
            if subject is not None and not isinstance(subject, str):
                return _bad_args("Параметр subject должен быть строкой.")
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
            slot_id = _as_int(args.get("slot_id"))
            if slot_id is None:
                return _bad_args("Параметр slot_id обязателен и должен быть целым числом.")
            return service.book_slot(conn, student_id, slot_id).to_dict()

        if name == "cancel_booking":
            slot_id = _as_int(args.get("slot_id"))
            if slot_id is None:
                return _bad_args("Параметр slot_id обязателен и должен быть целым числом.")
            return service.cancel_booking(conn, student_id, slot_id).to_dict()

    return {"ok": False, "code": "unknown_tool", "message": f"Инструмента «{name}» не существует."}
