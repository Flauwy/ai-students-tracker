from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_session
from app.api.schemas.user import UserResponse
from app.domain.session import StudentSession

router = APIRouter()


@router.get(
    "/me",
    responses={
        401: {"description": "Missing, invalid or expired Schedule token"},
        503: {"description": "Schedule authentication is not configured"},
    },
)
async def me(session: Annotated[StudentSession, Depends(get_session)]) -> UserResponse:
    return UserResponse.model_validate(session, from_attributes=True)
