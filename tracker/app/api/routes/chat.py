import json
import secrets
import time
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.api.dependencies import get_session
from app.api.errors import error_responses
from app.api.schemas.chat import ChatRequest, ChatResponse, ConfirmationRequest
from app.domain.session import StudentSession
from app.integrations.schedule_client import ScheduleClient
from app.llm import agent
from app.llm.provider import ToolCall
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


@router.post("/chat", response_model_exclude_none=True, summary="Send a message", responses=error_responses(400, 422, 504))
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
        confirmation_id = None

        def preview(action: str, details: dict) -> None:
            nonlocal confirmation_id
            confirmation_id = secrets.token_urlsafe(24)
            with db.session() as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO pending_actions
                       (student_id, confirmation_id, discipline_id, action, details, expires_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (session.student_id, confirmation_id, provider.discipline_id, action,
                     json.dumps(details), min(session.expires_at, int(time.time()) + 300)),
                )

        provider.confirm = preview
        reply = await agent.answer(provider, request.message)
        return ChatResponse(answer=reply, confirmation_id=confirmation_id)


@router.post("/chat/confirm", response_model_exclude_none=True, responses=error_responses(404, 422))
async def confirm(
    request: ConfirmationRequest,
    session: Annotated[StudentSession, Depends(get_session)],
) -> ChatResponse:
    if session.role != "student":
        raise HTTPException(403, "Чат доступен только студентам.")
    # Consume atomically before any network call, including on refusal.
    with db.session() as conn:
        row = conn.execute(
            """DELETE FROM pending_actions
               WHERE student_id = ? AND confirmation_id = ? AND expires_at > ?
                 AND (? IS NULL OR discipline_id = ?)
               RETURNING discipline_id, action, details""",
            (session.student_id, request.confirmation_id, int(time.time()),
             session.discipline_id, session.discipline_id),
        ).fetchone()
    if row is None:
        raise HTTPException(404)

    reply = "Действие отклонено."
    if request.confirmed:
        details = json.loads(row["details"])
        action = row["action"]
        key = "slot_id" if action == "book_slot" else "booking_id"

        def matches(name: str, current: dict) -> bool:
            return name == action and current == details

        async with ScheduleClient(token=session.token) as client:
            provider = ScheduleProvider(session, client, confirm=matches)
            provider.discipline_id = row["discipline_id"]
            call = ToolCall(request.confirmation_id, action, {key: details[key]})
            result = await agent.run_tool(provider, call)
            reply = result["message"]
            if result["ok"]:
                reply += f" Номер записи: {result['booking_id']}."
            elif result["code"] == "declined":
                reply = "Данные занятия изменились. Запросите подтверждение заново."

    with db.session() as conn:
        agent.save_message(conn, session.student_id, "assistant", reply)
    return ChatResponse(answer=reply)
