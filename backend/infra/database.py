"""Database infrastructure module.

SQLAlchemy setup with thread-safe connections and WAL mode for SQLite.
"""

import logging
import os
from typing import Any

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, event
from sqlalchemy.pool import QueuePool

logger = logging.getLogger(__name__)

# Initialize SQLAlchemy with thread-safe settings
db = SQLAlchemy(
    engine_options={
        "poolclass": QueuePool,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }
)


def init_db(app: "Flask") -> None:
    """Initialize database connection and set up WAL mode.

    Args:
        app: Flask application instance
    """
    with app.app_context():
        # Enable WAL mode for SQLite for better concurrency
        if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
            @event.listens_for(db.engine, "connect")
            def set_sqlite_pragma(dbapi_connection: Any, connection_record: Any) -> None:
                """Set SQLite pragmas for WAL mode and foreign keys."""
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA synchronous=NORMAL")
                cursor.execute("PRAGMA cache_size=10000")
                cursor.execute("PRAGMA temp_store=MEMORY")
                cursor.close()

            logger.info("SQLite WAL mode enabled")
        else:
            logger.info("Non-SQLite database, skipping WAL configuration")

        # Create tables if they don't exist
        from backend.models import User, Goal, Checkin, Insight, UserFact
        db.create_all()
        logger.info("Database tables created")
