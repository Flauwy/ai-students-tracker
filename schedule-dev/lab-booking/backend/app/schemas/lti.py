from pydantic import BaseModel
from typing import Optional


class TokenPayload(BaseModel):
    sub: str                          # moodle_user_id
    email: str
    name: str
    role: str                         # "student" | "instructor"
    course_id: str
    discipline_id: Optional[int] = None  # предзаданная дисциплина из LTI custom params
