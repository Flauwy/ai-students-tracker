from __future__ import annotations

import json
from typing import Any

from app import db, tools
from app.config import settings
from app.domain import repository as repo
from app.providers.base import SchedulingProvider
from app.llm import provider
from app.llm.prompts import build_system_prompt
from app.llm.provider import AssistantTurn, ToolCall


def _history(conn, student_id: int) -> list[dict[str, str]]:
    rows = conn.execute(
        "SELECT role, content FROM chat_messages WHERE student_id = ? ORDER BY id DESC LIMIT ?",
        (student_id, settings.history_limit),
    ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def _save_message(conn, student_id: int, role: str, content: str) -> None:
    conn.execute(
        "INSERT INTO chat_messages (student_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (student_id, role, content, db.now_str()),
    )


def _assistant_message(turn: AssistantTurn) -> dict[str, Any]:
    return {
        "role": "assistant",
        "content": turn.text or None,
        "tool_calls": [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": json.dumps(call.arguments, ensure_ascii=False),
                },
            }
            for call in turn.tool_calls
        ],
    }


async def _run_tool(scheduling: SchedulingProvider, call: ToolCall) -> dict[str, Any]:
    student_id = scheduling.student_id
    payload = await tools.call_tool(call.name, call.arguments, provider=scheduling)
    arguments = call.arguments
    result = payload
    if scheduling.mode == "schedule":
        # Keep student data and arbitrary model arguments out of the audit log.
        arguments = {}
        result = {key: payload[key] for key in ("ok", "code", "booking_id") if key in payload}
    with db.session() as conn:
        conn.execute(
            """INSERT INTO tool_calls_log (student_id, tool_name, arguments, result, is_error, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                student_id,
                call.name if call.name in scheduling.supported_tools else "unknown_tool",
                json.dumps(arguments, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False)[:4000],
                int(not payload.get("ok", False)),
                db.now_str(),
            ),
        )
    return payload


async def answer(scheduling: SchedulingProvider, text: str) -> str:
    student_id = scheduling.student_id
    subjects = await scheduling.subjects()
    with db.session() as conn:
        student = repo.get_student(conn, student_id)
        if student is None:
            raise ValueError("Студент не найден.")
        history = _history(conn, student_id)
        _save_message(conn, student_id, "user", text)

    schedule = scheduling.mode == "schedule"
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": build_system_prompt(
                full_name=student.full_name, group_name=student.group_name, subjects=subjects, schedule=schedule
            ),
        },
        *history,
        {"role": "user", "content": text},
    ]
    available = tools.schemas(subjects, schedule=schedule)
    schemas = [s for s in available if s["function"]["name"] in scheduling.supported_tools]

    reply = "Не получилось ответить. Попробуйте переформулировать вопрос."
    for _ in range(settings.max_tool_steps):
        turn = await provider.complete(messages, schemas)

        if not turn.tool_calls:
            reply = turn.text.strip() or reply
            break

        messages.append(_assistant_message(turn))
        for call in turn.tool_calls:
            payload = await _run_tool(scheduling, call)
            if schedule and (call.name in {"book_slot", "cancel_booking"} or not payload["ok"]):
                reply = payload["message"]
                if payload["ok"]:
                    reply += f" Номер записи: {payload['booking_id']}."
                with db.session() as conn:
                    _save_message(conn, student_id, "assistant", reply)
                return reply
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(payload, ensure_ascii=False),
                }
            )

    with db.session() as conn:
        _save_message(conn, student_id, "assistant", reply)
    return reply
