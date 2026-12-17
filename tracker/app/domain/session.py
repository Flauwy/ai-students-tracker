from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass(frozen=True)
class StudentSession:
    student_id: int
    moodle_user_id: str
    full_name: str
    role: str
    discipline_id: int | None
    expires_at: int
    token: str = field(repr=False)

    @property
    def expired(self) -> bool:
        return time.time() >= self.expires_at
