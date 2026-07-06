"""Payment Processing Service - главный пакет приложения"""

from src.core.config import settings
from src.core.database import get_db, AsyncSessionLocal

__version__ = "1.0.0"
__all__ = [
    "settings",
    "get_db",
    "AsyncSessionLocal",
    "__version__"
]