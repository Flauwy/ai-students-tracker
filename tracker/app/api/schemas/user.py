from pydantic import BaseModel


class UserResponse(BaseModel):
    student_id: int
    full_name: str
    role: str
    discipline_id: int | None
