from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_session
from app.api.errors import error_responses
from app.api.schemas.chat import ChatRequest, ChatResponse
from app.domain.session import StudentSession
from app.integrations.schedule_client import ScheduleClient
from app.llm import agent
from app.providers.schedule import ScheduleProvider

router = APIRouter()


async def select_discipline(provider: ScheduleProvider, requested: int | None) -> str | None:
    try:
        options = await provider.disciplines()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401, 403):
            raise HTTPException(exc.response.status_code, "Schedule отклонил сессию.") from None
        raise HTTPException(503, "Расписание недоступно.") from None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "Расписание недоступно.") from None

    if not options:
        return "Нет доступных дисциплин."
    selected = requested or provider.session.discipline_id
    if selected is None and len(options) > 1:
        choices = ", ".join(f"{d['id']} — {d['name']}" for d in options)
        return f"Выберите дисциплину и передайте discipline_id. Варианты: {choices}."
    if selected is not None and not any(d["id"] == selected for d in options):
        raise HTTPException(422, "Дисциплина недоступна.")
    provider.discipline_id = selected or options[0]["id"]
    return None


@router.post("/chat", summary="Send a message", responses=error_responses(400, 422, 504))
async def chat(
    request: ChatRequest,
    session: Annotated[StudentSession, Depends(get_session)],
) -> ChatResponse:
    if session.role != "student":
        raise HTTPException(403, "Чат доступен только студентам.")
    async with ScheduleClient(token=session.token) as client:
        provider = ScheduleProvider(session, client)
        prompt = await select_discipline(provider, request.discipline_id)
        if prompt:
            return ChatResponse(answer=prompt)
        return ChatResponse(answer=await agent.answer(provider, request.message))
