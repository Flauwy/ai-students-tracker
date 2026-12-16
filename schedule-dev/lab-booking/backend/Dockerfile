FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    fastapi "uvicorn[standard]" sqlalchemy asyncpg alembic \
    pylti pydantic-settings "python-jose[cryptography]" \
    fastapi-mail python-multipart httpx \
    pytest pytest-asyncio

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

RUN pip install --no-cache-dir 'sqlalchemy[asyncio]' setuptools
