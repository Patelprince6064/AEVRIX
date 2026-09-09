"""Structured logging with request tracing and metrics."""
import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from backend.app.core.config import get_settings

settings = get_settings()

# Context variables for request tracing
request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar("user_id", default=None)
mission_id_var: ContextVar[Optional[str]] = ContextVar("mission_id", default=None)
job_id_var: ContextVar[Optional[str]] = ContextVar("job_id", default=None)


class StructuredFormatter(logging.Formatter):
    """JSON structured log formatter with trace context."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add trace context
        req_id = request_id_var.get()
        if req_id:
            log_entry["request_id"] = req_id
        uid = user_id_var.get()
        if uid:
            log_entry["user_id"] = uid
        mid = mission_id_var.get()
        if mid:
            log_entry["mission_id"] = mid
        jid = job_id_var.get()
        if jid:
            log_entry["job_id"] = jid

        # Add exception info
        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = {
                "type": type(record.exc_info[1]).__name__,
                "message": str(record.exc_info[1]),
            }

        # Add extra fields
        for key in ["duration_ms", "status_code", "method", "path", "service", "event", "component"]:
            val = getattr(record, key, None)
            if val is not None:
                log_entry[key] = val

        # Sanitize secrets
        message = log_entry.get("message", "")
        if "sk-" in message:
            import re
            message = re.sub(r"sk-[a-zA-Z0-9_-]{20,}", "sk-***[REDACTED]***", message)
            log_entry["message"] = message
        if "password" in message.lower():
            import re
            message = re.sub(r'(password["\s:=]+)\S+', r'\1***[REDACTED]***', message, flags=re.IGNORECASE)
            log_entry["message"] = message

        return json.dumps(log_entry, default=str)


class HumanReadableFormatter(logging.Formatter):
    """Human-readable formatter for development."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = self.formatTime(record, "%Y-%m-%d %H:%M:%S")
        level = record.levelname.ljust(8)
        message = record.getMessage()

        # Add trace context
        req_id = request_id_var.get()
        trace = f" [req={req_id}]" if req_id else ""

        return f"[{timestamp}] [{level}] [{record.name}]{trace} {message}"


def setup_structured_logging() -> logging.Logger:
    """Configure structured or human-readable logging based on environment."""
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    root_logger = logging.getLogger("nova")
    root_logger.setLevel(log_level)

    # Remove existing handlers
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    if settings.STRUCTURED_LOGGING_ENABLED and settings.APP_ENV == "production":
        handler.setFormatter(StructuredFormatter())
    else:
        handler.setFormatter(HumanReadableFormatter())

    root_logger.addHandler(handler)

    # Suppress noisy libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

    return root_logger


class RequestContextFilter:
    """Logging filter that adds request context."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get() or ""
        record.user_id = user_id_var.get() or ""
        record.mission_id = mission_id_var.get() or ""
        record.job_id = job_id_var.get() or ""
        return True


def generate_request_id() -> str:
    """Generate a unique request ID."""
    return uuid.uuid4().hex[:12]


def set_request_context(
    request_id: Optional[str] = None,
    user_id: Optional[str] = None,
    mission_id: Optional[str] = None,
    job_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Set request context variables. Returns token dict for resetting."""
    tokens = {}
    if request_id:
        tokens["request_id"] = request_id_var.set(request_id)
    if user_id:
        tokens["user_id"] = user_id_var.set(user_id)
    if mission_id:
        tokens["mission_id"] = mission_id_var.set(mission_id)
    if job_id:
        tokens["job_id"] = job_id_var.set(job_id)
    return tokens


def reset_request_context(tokens: Dict[str, Any]) -> None:
    """Reset request context from tokens."""
    for var_name, token in tokens.items():
        if var_name == "request_id":
            request_id_var.reset(token)
        elif var_name == "user_id":
            user_id_var.reset(token)
        elif var_name == "mission_id":
            mission_id_var.reset(token)
        elif var_name == "job_id":
            job_id_var.reset(token)
