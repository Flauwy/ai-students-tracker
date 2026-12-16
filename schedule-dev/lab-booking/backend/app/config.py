import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Загружаем app.env по абсолютному пути — работает в любом CWD и в воркерах
_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_here, "app.env"))


class Settings(BaseSettings):
    DATABASE_URL: str
    LTI_CONSUMER_KEY: str
    LTI_CONSUMER_SECRET: str
    JWT_SECRET: str
    JWT_EXPIRE_MINUTES: int = 30
    FRONTEND_URL: str
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""


settings = Settings()
