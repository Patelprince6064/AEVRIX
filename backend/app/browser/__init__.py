"""Browser Agent — controlled browser interaction for AEVRIX."""
from backend.app.browser.service import BrowserService
from backend.app.browser.security import BrowserSecurity, URLValidationResult
from backend.app.browser.state import BrowserSession, BrowserAction, BrowserObservation, BrowserSessionStatus

__all__ = [
    "BrowserService",
    "BrowserSecurity",
    "URLValidationResult",
    "BrowserSession",
    "BrowserAction",
    "BrowserObservation",
    "BrowserSessionStatus",
]
