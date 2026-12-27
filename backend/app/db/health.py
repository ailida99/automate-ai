from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import text

from app.db.session import get_engine

logger = logging.getLogger(__name__)


@dataclass
class DatabaseHealth:
    ok: bool
    backend: str
    error: str | None = None


def check_database() -> DatabaseHealth:
    engine = get_engine()
    backend = engine.url.get_backend_name()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return DatabaseHealth(ok=True, backend=backend)
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
        return DatabaseHealth(ok=False, backend=backend, error=str(exc))