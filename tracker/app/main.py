from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db
from app.api.errors import error_responses, register_error_handlers
from app.api.routes import chat, health, history, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AI Students Tracker", version="0.2.0", lifespan=lifespan)
register_error_handlers(app)
app.include_router(health.router)
protected_errors = error_responses(401, 403, 500, 503)
app.include_router(users.router, prefix="/api", responses=protected_errors)
app.include_router(chat.router, prefix="/api", responses=protected_errors)
app.include_router(history.router, prefix="/api", responses=protected_errors)
