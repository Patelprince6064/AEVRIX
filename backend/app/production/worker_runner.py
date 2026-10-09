"""Standalone background worker runner for AEVRIX production deployment.

Allows running background task execution as an isolated worker service,
decoupled from the main HTTP API process.
"""
import asyncio
import logging
import os
import signal
import sys

# Ensure workspace root is in sys.path
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from backend.app.core.config import get_settings
from backend.app.core.logging import logger
from backend.app.db.database import init_db
from backend.app.production.recovery import get_startup_recovery
from backend.app.production.worker import get_worker_pool

settings = get_settings()


async def main() -> None:
    """Run worker pool loop with graceful shutdown handling."""
    logger.info("=== AEVRIX Production Background Worker Starting ===")
    logger.info("Environment: %s | Worker Count: %s", settings.APP_ENV, settings.WORKER_COUNT)

    # 1. Initialize database connection & tables
    logger.info("Initializing database...")
    await init_db()

    # 2. Run startup recovery for any stale jobs
    logger.info("Running stale job recovery...")
    recovery = get_startup_recovery()
    results = await recovery.recover()
    logger.info("Startup recovery completed: %s", results)

    # 3. Start worker pool
    pool = get_worker_pool()
    await pool.start()
    logger.info("Worker pool active with %d workers.", pool.active_count)

    # 4. Setup termination event
    stop_event = asyncio.Event()

    def handle_signal():
        logger.info("Termination signal received. Initiating graceful shutdown...")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, handle_signal)
        except (NotImplementedError, RuntimeError):
            # Windows or restricted environments
            pass

    try:
        await stop_event.wait()
    finally:
        logger.info("Stopping worker pool...")
        await pool.stop()
        logger.info("Worker pool gracefully stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Worker process exited.")
