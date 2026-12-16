from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.config import settings


class ProviderError(RuntimeError): ...


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class AssistantTurn:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {"__unparsed__": raw}
    return parsed if isinstance(parsed, dict) else {"__unparsed__": parsed}


def _payload(messages: list[dict], tools: list[dict]) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": settings.llm_temperature,
        "max_tokens": settings.llm_max_tokens,
        "stream": False,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if "11434" in settings.llm_base_url:
        payload["keep_alive"] = settings.llm_keep_alive
    return payload


async def complete(messages: list[dict], tools: list[dict]) -> AssistantTurn:
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
            response = await client.post(url, headers=headers, json=_payload(messages, tools))
    except httpx.HTTPError as exc:
        raise ProviderError(
            f"нет соединения с моделью по адресу {settings.llm_base_url} ({exc.__class__.__name__}). "
            "Проверьте, что Ollama запущена: ollama serve"
        ) from exc

    if response.status_code >= 400:
        raise ProviderError(f"LLM вернула {response.status_code}: {response.text[:500]}")

    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        raise ProviderError(f"Пустой ответ модели: {str(data)[:500]}")

    message = choices[0].get("message") or {}
    tool_calls = [
        ToolCall(
            id=call.get("id") or f"call_{index}",
            name=(call.get("function") or {}).get("name", ""),
            arguments=_parse_arguments((call.get("function") or {}).get("arguments")),
        )
        for index, call in enumerate(message.get("tool_calls") or [])
    ]
    return AssistantTurn(text=message.get("content") or "", tool_calls=tool_calls)
