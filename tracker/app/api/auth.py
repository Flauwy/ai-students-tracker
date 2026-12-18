import os
from typing import Literal

import jwt
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ScheduleClaims(BaseModel):
    model_config = ConfigDict(strict=True)

    sub: str = Field(pattern=r"^\S+$")
    name: str = Field(pattern=r"\S")
    role: Literal["student", "instructor"]
    discipline_id: int | None = None
    exp: int


def verify_token(token: str | None) -> ScheduleClaims:
    unauthorized = HTTPException(
        status_code=401,
        detail="Missing, invalid or expired Schedule token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise unauthorized

    secret = os.getenv("SCHEDULE_JWT_SECRET")
    if not secret or not secret.strip():
        raise HTTPException(status_code=503, detail="Schedule authentication is not configured")

    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
        return ScheduleClaims.model_validate(payload)
    except (jwt.InvalidTokenError, ValidationError, TypeError, OverflowError):
        raise unauthorized from None
