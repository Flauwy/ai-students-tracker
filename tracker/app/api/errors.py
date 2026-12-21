import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.llm.provider import ProviderError


DESCRIPTIONS = {
    400: "Некорректный запрос",
    401: "Требуется авторизация",
    403: "Доступ запрещён",
    404: "Запрошенный ресурс не найден",
    405: "Этот метод не поддерживается для указанного адреса",
    422: "Некорректные данные запроса",
    500: "Внутренняя ошибка сервера",
    503: "Сервис недоступен",
    504: "Истекло время ожидания ответа модели",
}


class ErrorResponse(BaseModel):
    detail: str


def error_responses(*codes: int) -> dict:
    return {
        code: {"model": ErrorResponse, "description": DESCRIPTIONS[code]}
        for code in codes
    }


def error(status: int, detail: str, headers=None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": detail}, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        detail = str(exc.detail)
        if exc.status_code in {400, 404, 405}:
            detail = DESCRIPTIONS[exc.status_code]
        return error(exc.status_code, detail, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issue = exc.errors()[0]
        if issue["type"] == "json_invalid":
            return error(400, "Проверьте синтаксис JSON.")
        if issue["type"] == "extra_forbidden":
            return error(422, "В запросе есть лишнее поле. Оставьте только message.")
        if issue["loc"] == ("query", "limit"):
            return error(422, "Укажите в поле limit целое число от 1 до 100.")
        if issue["loc"] == ("body", "message"):
            return error(422, "Укажите в поле message текст длиной от 1 до 4000 символов.")
        if issue["loc"] == ("body",):
            return error(422, "Передайте JSON-объект с полем message.")
        return error(422, DESCRIPTIONS[422])

    @app.exception_handler(ProviderError)
    async def provider_error(request: Request, exc: ProviderError):
        if isinstance(exc.__cause__, (httpx.TimeoutException, TimeoutError)):
            return error(504, DESCRIPTIONS[504])
        return error(503, "Сервис ИИ недоступен.")

    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception):
        return error(500, DESCRIPTIONS[500])
