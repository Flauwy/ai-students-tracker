from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Student:
    student_id: int
    full_name: str
    group_name: str
    login: str


@dataclass(frozen=True)
class LabStatus:
    lab_id: int
    subject: str
    title: str
    deadline: str
    status: str
    grade: int | None


@dataclass(frozen=True)
class Slot:
    slot_id: int
    lab_id: int
    subject: str
    lab_title: str
    date_time: str
    room: str


@dataclass(frozen=True)
class BookingOutcome:
    ok: bool
    code: str
    message: str
    slot: Slot | None = None

    def to_dict(self) -> dict:
        payload = {"ok": self.ok, "code": self.code, "message": self.message}
        if self.slot is not None:
            payload["slot"] = {
                "slot_id": self.slot.slot_id,
                "subject": self.slot.subject,
                "lab_title": self.slot.lab_title,
                "date_time": self.slot.date_time,
                "room": self.slot.room,
            }
        return payload
