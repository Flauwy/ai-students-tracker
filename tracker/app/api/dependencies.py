from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import db
from app.api.auth import verify_token
from app.domain.repository import resolve_schedule_student
from app.domain.session import StudentSession

bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")


def get_session(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> StudentSession:
    token = credentials.credentials if credentials else None
    claims = verify_token(token)
    with db.session() as conn:
        student_id = resolve_schedule_student(conn, claims.sub, claims.name)
    return StudentSession(
        student_id=student_id,
        moodle_user_id=claims.sub,
        full_name=claims.name,
        role=claims.role,
        discipline_id=claims.discipline_id,
        expires_at=claims.exp,
        token=token,
    )
