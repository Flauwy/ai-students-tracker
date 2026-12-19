from typing import Any, Protocol


class SchedulingProvider(Protocol):
    student_id: int
    cancellation_key: str
    supported_tools: frozenset[str]

    async def subjects(self) -> list[str]: ...

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]: ...
