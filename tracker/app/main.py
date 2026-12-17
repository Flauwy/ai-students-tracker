from fastapi import FastAPI

from app.api.routes import health

app = FastAPI(title="AI Students Tracker", version="0.2.0")
app.include_router(health.router)
