from collections.abc import Callable
from datetime import date
from typing import Any

import httpx

from app.domain.session import StudentSession
from app.integrations.schedule_client import ScheduleClient


def action_summary(name: str, details: dict[str, Any]) -> str:
    if name == "book_slot":
        action = f"Записаться на слот №{details['slot_id']}"
    else:
        action = f"Отменить запись №{details['booking_id']}"
    summary = (
        f"{action} — {details['discipline_name']}, {details['date']}, "
        f"пара {details['pair_number']} ({details['time_start']}–{details['time_end']}), "
        f"{details['room_name']}"
    )
    return "".join(c for c in summary if c.isprintable())


class ScheduleProvider:
    supported_tools = frozenset({
        "whoami", "list_disciplines", "list_rooms", "list_available_slots",
        "list_my_bookings", "book_slot", "cancel_booking",
    })
    mode = "schedule"

    def __init__(
        self, session: StudentSession, client: ScheduleClient,
        *, confirm: Callable[[str, dict[str, Any]], bool | None] | None = None,
    ):
        self.confirm = confirm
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
        return [d["name"] for d in await self.disciplines() if d["id"] == self.discipline_id]

    async def available_slots(self, args: dict[str, Any]) -> list[dict[str, Any]]:
        discipline = next((d for d in await self.disciplines() if d["id"] == self.discipline_id), None)
        if discipline is None:
            raise ValueError("Выберите доступную дисциплину.")
        start = max(args.get("date_from") or discipline["date_from"], discipline["date_from"])
        end = min(args.get("date_to") or discipline["date_to"], discipline["date_to"])
        if start > end:
            return []
        slots = await self.client.get_slots(discipline["id"], date_from=start, date_to=end)
        my_slot_ids = {b["slot_id"] for b in await self.client.get_my_bookings() if b["status"] == "active"}
        today = date.today().isoformat()
        return [
            {"slot_id": s["id"], **{k: s[k] for k in (
                "date", "pair_number", "time_start", "time_end", "room_name", "available", "capacity"
            )}}
            for s in slots
            if start <= s["date"] <= end and s["date"] > today
            and s["room_id"] == discipline["room_id"] and s["id"] not in my_slot_ids
            and not s["is_blocked"] and s["available"] > 0
        ]

    async def my_bookings(self) -> list[dict[str, Any]]:
        bookings = await self.client.get_my_bookings()
        return [
            {
                "booking_id": b["id"], "slot_id": b["slot_id"],
                "discipline_id": b["discipline_id"], "discipline_name": b["discipline_name"],
                "date": b["slot_date"], "pair_number": b["pair_number"],
                "time_start": b["time_start"], "time_end": b["time_end"],
                "room_name": b["room_name"], "status": b["status"], "attended": b["attended"],
            }
            for b in bookings
            if b["status"] == "active" and b["moodle_user_id"] == self.session.moodle_user_id
            and (self.session.discipline_id is None or b["discipline_id"] == self.session.discipline_id)
        ]

    def _confirmation(self, name: str, details: dict[str, Any]) -> dict[str, Any] | None:
        decision = self.confirm(name, details) if self.confirm else False
        if decision is True:
            return None
        if decision is None:
            return {"ok": False, "code": "pending", "message": action_summary(name, details) + "?"}
        message = "Запись не подтверждена." if name == "book_slot" else "Отмена не подтверждена."
        return {"ok": False, "code": "declined", "message": message}

    async def book_slot(self, slot_id: int) -> dict[str, Any]:
        slots = await self.available_slots({})
        slot = next((s for s in slots if s["slot_id"] == slot_id), None)
        if slot is None or self.discipline_id is None:
            return {"ok": False, "code": "unavailable", "message": "Слот недоступен или уже забронирован."}
        discipline = next(d for d in await self.disciplines() if d["id"] == self.discipline_id)
        slot["discipline_name"] = discipline["name"]
        if result := self._confirmation("book_slot", slot):
            return result
        booking = await self.client.book_slot(slot_id, self.discipline_id)
        return {"ok": True, "booking_id": booking["id"], "slot": slot, "message": "Запись создана."}

    async def cancel_booking(self, booking_id: int) -> dict[str, Any]:
        bookings = await self.my_bookings()
        booking = next((b for b in bookings if b["booking_id"] == booking_id), None)
        if booking is None:
            return {"ok": False, "code": "not_found", "message": "Такой активной записи у вас нет."}
        if result := self._confirmation("cancel_booking", booking):
            return result
        await self.client.cancel_booking(booking_id)
        return {"ok": True, "booking_id": booking_id, "message": "Запись отменена."}

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            return await self._execute(name, args)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            message = {
                401: "Сессия истекла. Войдите повторно.",
                403: "Нет доступа к этой операции.",
                404: "Запись или слот не найдены.",
                409: "Слот занят, заблокирован или запись уже изменилась. Обновите список.",
                422: "Schedule отклонил параметры запроса.",
            }.get(status, "Ошибка Schedule. Проверьте свои записи.")
            return {"ok": False, "code": f"http_{status}", "message": message}
        except httpx.RequestError:
            return {"ok": False, "code": "network_error", "message": "Сбой связи. Проверьте свои записи."}
        except (ValueError, KeyError, TypeError):
            return {"ok": False, "code": "invalid_response", "message": "Не удалось прочитать данные Schedule."}

    async def _execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if self.session.expired:
            return {"ok": False, "code": "session_expired", "message": "Сессия истекла. Войдите повторно."}
        if name == "cancel_booking":
            return await self.cancel_booking(args["booking_id"])
        if name == "book_slot":
            return await self.book_slot(args["slot_id"])
        if name == "list_my_bookings":
            return {"ok": True, "bookings": await self.my_bookings()}
        if name == "list_available_slots":
            slots = await self.available_slots(args)
            return {"ok": True, "slots": slots[:20], "total": len(slots)}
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
