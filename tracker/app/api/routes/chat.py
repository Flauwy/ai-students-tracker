from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_session
from app.api.schemas.chat import ChatRequest, ChatResponse
from app.domain.session import StudentSession
from app.llm import agent
from app.llm.provider import ProviderError

router = APIRouter()


async def answer(session: StudentSession, text: str) -> str:
    return await agent.answer(session.student_id, text)


@router.post("/chat")
async def chat(
    request: ChatRequest,
    session: Annotated[StudentSession, Depends(get_session)],
) -> ChatResponse:
    try:
        reply = await answer(session, request.message)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail="AI service unavailable") from exc
    return ChatResponse(answer=reply)
