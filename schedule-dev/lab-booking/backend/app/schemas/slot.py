from pydantic import BaseModel
from datetime import date
from typing import Optional


class SlotOut(BaseModel):
    id: int
    room_id: int
    room_name: Optional[str] = None
    date: date
    pair_number: int
    time_start: str
    time_end: str
    capacity: int
    is_blocked: bool
    booked_count: int = 0
    available: int = 0

    model_config = {"from_attributes": True}
