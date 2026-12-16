from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError
from app.config import settings


def create_session_token(
    user_id: str,
    email: str,
    fullname: str,
    role: str,
    course_id: str,
    discipline_id: Optional[int] = None,
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,
        "email": email,
        "name": fullname,
        "role": role,
        "course_id": course_id,
        "exp": expire,
    }
    if discipline_id is not None:
        payload["discipline_id"] = discipline_id
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except JWTError as e:
        raise ValueError(f"Invalid token: {e}")
