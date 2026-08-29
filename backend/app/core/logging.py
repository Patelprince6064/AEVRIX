"""Structured logging configuration for AEVRIX Backend."""
import logging
import sys
import time
from typing import Any, Dict


class SafeFormatter(logging.Formatter):
    """Formatter that strips sensitive information and formats clean logs."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = self.formatTime(record, self.datefmt or "%Y-%m-%d %H:%M:%S")
        level = record.levelname.ljust(8)
        message = record.getMessage()

        # Sanitize any accidental API key leaks in logs
        if "sk-" in message:
            import re
            message = re.sub(r"sk-[a-zA-Z0-9_-]{20,}", "sk-***[REDACTED]***", message)

        return f"[{timestamp}] [{level}] [{record.name}] {message}"


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure root and nova loggers."""
    log_level = getattr(logging, level.upper(), logging.INFO)

    root_logger = logging.getLogger("nova")
    root_logger.setLevel(log_level)

    # Avoid duplicate handlers if called multiple times
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        handler.setFormatter(SafeFormatter())
        root_logger.addHandler(handler)

    return root_logger


logger = setup_logging()
