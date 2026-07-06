"""Ядро приложения: настройки, база данных, общие компоненты"""

from src.core.config import settings
from src.core.database import get_db, AsyncSessionLocal, engine

__all__ = [
    "settings",
    "get_db",
    "AsyncSessionLocal",
    "engine"
]