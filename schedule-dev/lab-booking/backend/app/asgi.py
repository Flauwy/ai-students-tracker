import sys
import os

# Корень проекта — директория над app/
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Меняем рабочую директорию — pydantic-settings будет искать app.env отсюда
os.chdir(PROJECT_ROOT)

# Добавляем корень в sys.path
sys.path.insert(0, PROJECT_ROOT)

from app.main import app  # noqa: F401

application = app
