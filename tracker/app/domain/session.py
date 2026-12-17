from dataclasses import dataclass, field


@dataclass(frozen=True)
class StudentSession:
    student_id: int
    moodle_user_id: str | None
    full_name: str
    role: str
    discipline_id: int | None
    token: str | None = field(default=None, repr=False)
