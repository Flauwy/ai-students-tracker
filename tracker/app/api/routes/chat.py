from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_session
from app.api.errors import error_responses
from app.api.schemas.chat import ChatRequest, ChatResponse
from app.domain.session import StudentSession
from app.llm import agent

router = APIRouter()


async def answer(session: StudentSession, text: str) -> str:
    return await agent.answer(session.student_id, text)


@router.post("/chat", summary="Send a message", responses=error_responses(400, 422, 504))
async def chat(
    request: ChatRequest,
    session: Annotated[StudentSession, Depends(get_session)],
) -> ChatResponse:
    reply = await answer(session, request.message)
    return ChatResponse(answer=reply)
