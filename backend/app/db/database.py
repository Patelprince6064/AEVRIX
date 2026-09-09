import os
import sys
from typing import Any, AsyncGenerator

# Ensure workspace root is in sys.path
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from backend.app.core.config import get_settings
from backend.app.core.logging import logger

settings = get_settings()

# Configure engine arguments
engine_kwargs: dict[str, Any] = {
    "echo": False,
    "future": True,
}

# SQLite specific connect args for async
if settings.DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
    engine_kwargs["pool_timeout"] = 30
else:
    # PostgreSQL connection pooling
    engine_kwargs["pool_size"] = settings.DB_POOL_SIZE
    engine_kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
    engine_kwargs["pool_timeout"] = settings.DB_POOL_TIMEOUT
    engine_kwargs["pool_recycle"] = settings.DB_POOL_RECYCLE
    engine_kwargs["pool_pre_ping"] = True

engine: AsyncEngine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

if settings.DATABASE_URL.startswith("sqlite"):
    from sqlalchemy import event

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def init_db() -> None:
    """Initialize database tables and synchronize missing columns."""
    from backend.app.db import models  # Ensure models are loaded
    import re
    from sqlalchemy import inspect, text

    logger.info(f"Connecting to database: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        def sync_columns(sync_conn):
            inspector = inspect(sync_conn)
            table_names = set(inspector.get_table_names())
            for table_name, table in Base.metadata.tables.items():
                if table_name in table_names and re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
                    existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
                    for col in table.columns:
                        if col.name not in existing_cols and re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', col.name):
                            col_type = "TEXT" if "VARCHAR" in str(col.type) or "TEXT" in str(col.type) or "JSON" in str(col.type) else str(col.type)
                            try:
                                sync_conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {col_type}"))
                                logger.info(f"Added missing column {col.name} to {table_name}")
                            except Exception as ex:
                                logger.warning(f"Could not add column {col.name} to {table_name}: {ex}")

        await conn.run_sync(sync_columns)
    logger.info("Database tables initialized successfully.")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for providing database sessions."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


if __name__ == "__main__":
    import asyncio
    print("Initializing database...")
    asyncio.run(init_db())
    print("Database initialization complete.")
