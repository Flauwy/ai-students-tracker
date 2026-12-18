from typing import Any, Protocol


class SchedulingProvider(Protocol):
    student_id: int
    supported_tools: frozenset[str]

    async def subjects(self) -> list[str]: ...

    async def execute(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...
