"""Базовая модель SQLAlchemy"""

from sqlalchemy.ext.declarative import declarative_base

# Создаем общий Base для всех моделей
Base = declarative_base()

__all__ = ["Base"]