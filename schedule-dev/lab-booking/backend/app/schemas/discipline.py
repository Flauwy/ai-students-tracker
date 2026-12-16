from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional


class DisciplineCreate(BaseModel):
    name: str
    track: str              # robotics | neural
    semester: str           # autumn | spring
    date_from: date
    date_to: date
    required_visits: int = 24
    room_id: int
    enabled_pairs: list[int] = [1, 2, 3, 4, 5]   # какие пары генерировать
    enabled_days: list[int] = [0, 1, 2, 3, 4]    # какие дни (0=Пн ... 4=Пт)


class DisciplineUpdate(BaseModel):
    name: Optional[str] = None
    required_visits: Optional[int] = None


class DisciplineOut(BaseModel):
    id: int
    name: str
    track: str
    semester: str
    date_from: date
    date_to: date
    required_visits: int
    room_id: int
    enabled_pairs: list[int] = [1, 2, 3, 4, 5]
    enabled_days: list[int] = [0, 1, 2, 3, 4]
    created_at: datetime

    model_config = {"from_attributes": True}
