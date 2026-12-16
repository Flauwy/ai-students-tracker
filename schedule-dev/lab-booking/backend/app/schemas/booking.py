from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class BookingCreate(BaseModel):
    slot_id: int
    discipline_id: int


class AttendanceUpdate(BaseModel):
    attended: Optional[bool]


class BookingOut(BaseModel):
    id: int
    slot_id: int
    discipline_id: Optional[int]
    moodle_user_id: str
    user_email: Optional[str]
    user_fullname: Optional[str]
    status: str
    attended: Optional[bool]
    booked_at: datetime
    cancelled_at: Optional[datetime]

    model_config = {"from_attributes": True}


class BookingWithSlot(BookingOut):
    slot_date: Optional[str] = None
    pair_number: Optional[int] = None
    time_start: Optional[str] = None
    time_end: Optional[str] = None
    discipline_name: Optional[str] = None
    room_name: Optional[str] = None


class AdminBookingOut(BookingOut):
    slot_date: Optional[str] = None
    pair_number: Optional[int] = None
    time_start: Optional[str] = None
    time_end: Optional[str] = None
    discipline_name: Optional[str] = None
    room_name: Optional[str] = None
