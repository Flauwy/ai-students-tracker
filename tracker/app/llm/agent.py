from __future__ import annotations

import json
from typing import Any

from app import db, tools
from app.config import settings
from app.domain import repository as repo
from app.domain import service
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


def _run_tool(student_id: int, call: ToolCall) -> dict[str, Any]:
    payload = tools.call_tool(call.name, call.arguments, student_id=student_id)
    with db.session() as conn:
        conn.execute(
            """INSERT INTO tool_calls_log (student_id, tool_name, arguments, result, is_error, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                student_id,
                call.name,
                json.dumps(call.arguments, ensure_ascii=False),
                json.dumps(payload, ensure_ascii=False)[:4000],
                int(not payload.get("ok", False)),
                db.now_str(),
            ),
        )
    return payload


async def answer(student_id: int, text: str) -> str:
    with db.session() as conn:
        student = repo.get_student(conn, student_id)
        if student is None:
            raise ValueError("Студент не найден.")
        subjects = service.subjects(conn)
        history = _history(conn, student_id)
        _save_message(conn, student_id, "user", text)

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": build_system_prompt(
                full_name=student.full_name, group_name=student.group_name, subjects=subjects
            ),
        },
        *history,
        {"role": "user", "content": text},
    ]
    schemas = tools.schemas(subjects)

    reply = "Не получилось ответить. Попробуйте переформулировать вопрос."
    for _ in range(settings.max_tool_steps):
        turn = await provider.complete(messages, schemas)

        if not turn.tool_calls:
            reply = turn.text.strip() or reply
            break

        messages.append(_assistant_message(turn))
        for call in turn.tool_calls:
            payload = _run_tool(student_id, call)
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
