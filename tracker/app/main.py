from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db
from app.api.routes import chat, health, history, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AI Students Tracker", version="0.2.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(users.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(history.router, prefix="/api")
