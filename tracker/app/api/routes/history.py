from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app import db
from app.api.dependencies import get_session
from app.api.errors import error_responses
from app.api.schemas.history import HistoryResponse
from app.domain.repository import list_chat_messages
from app.domain.session import StudentSession

router = APIRouter()


@router.get("/chat/history", summary="Get recent messages", responses=error_responses(422))
def history(
    session: Annotated[StudentSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> HistoryResponse:
    with db.session() as conn:
        messages = list_chat_messages(conn, session.student_id, limit)
    return HistoryResponse(messages=messages)
