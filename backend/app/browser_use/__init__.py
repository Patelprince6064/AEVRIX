"""Browser Use integration — autonomous LLM-driven browser tasks for AEVRIX.

AEVRIX remains the central orchestrator. This package exposes browser-use
(the open-source library) as a specialized execution capability invoked
through the existing agent tool-calling architecture and REST API.
"""

from backend.app.browser_use.schemas import (
    BrowserUseTaskRequest,
    BrowserUseTaskResponse,
    BrowserUseTaskStatus,
)
from backend.app.browser_use.service import BrowserUseTaskService, get_browser_use_service

__all__ = [
    "BrowserUseTaskRequest",
    "BrowserUseTaskResponse",
    "BrowserUseTaskStatus",
    "BrowserUseTaskService",
    "get_browser_use_service",
]
