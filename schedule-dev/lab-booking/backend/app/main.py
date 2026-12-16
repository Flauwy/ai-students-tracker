import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import engine, Base
import app.models  # noqa: F401 — регистрируем все модели до create_all
from app.routers import lti, slots, bookings, admin, disciplines


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Lab Booking Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(lti.router)
app.include_router(disciplines.router, prefix="/api")
app.include_router(slots.router,       prefix="/api")
app.include_router(bookings.router,    prefix="/api")
app.include_router(admin.router,       prefix="/api/admin")


@app.get("/health")
async def health():
    return {"status": "ok"}


# Статические файлы React — монтируем последними
_www = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "www")

if os.path.isdir(_www):
    app.mount("/assets", StaticFiles(directory=os.path.join(_www, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        """SPA fallback — все неизвестные маршруты отдают index.html"""
        return FileResponse(os.path.join(_www, "index.html"))
