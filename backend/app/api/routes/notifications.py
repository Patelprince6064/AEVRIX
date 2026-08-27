from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from pydantic import BaseModel
from typing import Dict, Any

from backend.app.notifications.service import NotificationService
from backend.app.core.logging import logger

router = APIRouter(prefix="/notifications", tags=["Notifications"])

# In-memory notification service (singleton)
_notification_service: Optional[NotificationService] = None


def get_notification_service() -> NotificationService:
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService()
    return _notification_service


@router.get("", summary="Get user notifications")
async def get_notifications(
    unread_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
):
    service = get_notification_service()
    notifications = service.get_notifications("default_user", unread_only=unread_only, limit=limit)
    unread_count = service.get_unread_count("default_user")
    return {"notifications": notifications, "unread_count": unread_count}


@router.patch("/{notification_id}/read", summary="Mark notification as read")
async def mark_notification_read(notification_id: str):
    service = get_notification_service()
    success = service.mark_read(notification_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"read": True}


@router.get("/preferences", summary="Get notification preferences")
async def get_preferences():
    service = get_notification_service()
    prefs = service.get_preferences("default_user")
    return prefs


@router.patch("/preferences", summary="Update notification preferences")
async def update_preferences(updates: Dict[str, Any]):
    service = get_notification_service()
    prefs = service.update_preferences("default_user", updates)
    return prefs
