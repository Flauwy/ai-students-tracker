import os

import jwt
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ScheduleClaims(BaseModel):
    model_config = ConfigDict(strict=True)

    sub: str = Field(pattern=r"^\S+$")
    name: str = Field(pattern=r"\S")
    role: str = Field(min_length=1)
    discipline_id: int | None = None
    exp: int


def verify_token(token: str | None) -> ScheduleClaims:
    unauthorized = HTTPException(
        status_code=401,
        detail="Токен Schedule отсутствует, недействителен или просрочен.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise unauthorized

    secret = os.getenv("SCHEDULE_JWT_SECRET")
    if not secret or not secret.strip():
        raise HTTPException(status_code=503, detail="Авторизация через Schedule не настроена.")

    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
        claims = ScheduleClaims.model_validate(payload)
    except (jwt.InvalidTokenError, ValidationError, TypeError, OverflowError):
        raise unauthorized from None

    if claims.role not in {"student", "instructor"}:
        raise HTTPException(status_code=403, detail="Эта роль пользователя Schedule не поддерживается.")
    return claims
