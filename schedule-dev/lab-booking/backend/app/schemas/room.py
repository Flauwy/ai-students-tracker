from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class RoomOut(BaseModel):
    id: int
    name: str
    capacity: int
    description: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
