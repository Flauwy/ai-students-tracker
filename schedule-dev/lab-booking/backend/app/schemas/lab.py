from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class LabCreate(BaseModel):
    name: str
    description: Optional[str] = None
    capacity: int = 1


class LabUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    capacity: Optional[int] = None


class LabOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    capacity: int
    created_at: datetime

    model_config = {"from_attributes": True}
