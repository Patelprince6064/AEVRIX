"""Admin API routes for system management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.auth.models import AuditLog, User, APIKey, UserSession
from backend.app.db.database import get_db
from backend.app.core.logging import logger

router = APIRouter(prefix="/admin", tags=["Admin"])


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """Require admin role."""
    if current_user.get("role") not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "AUTHORIZATION_ERROR", "message": "Admin access required"},
        )
    return current_user


@router.get("/health")
async def system_health(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get system health status."""
    user_count = await db.execute(select(func.count(User.id)))
    active_sessions = await db.execute(
        select(func.count(UserSession.id)).where(UserSession.is_active == True)
    )
    api_key_count = await db.execute(
        select(func.count(APIKey.id)).where(APIKey.is_active == True)
    )

    return {
        "status": "healthy",
        "users": user_count.scalar() or 0,
        "active_sessions": active_sessions.scalar() or 0,
        "active_api_keys": api_key_count.scalar() or 0,
    }


@router.get("/users")
async def list_users(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users (admin only)."""
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "username": u.username,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.get("/audit-logs")
async def list_audit_logs(
    limit: int = 100,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List recent audit logs (admin only)."""
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    )
    logs = result.scalars().all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "ip_address": l.ip_address,
            "success": l.success,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]


@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a user account (admin only)."""
    if user_id == admin["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION_ERROR", "message": "Cannot deactivate yourself"},
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "User not found"},
        )

    user.is_active = False
    await db.commit()

    # Revoke all sessions
    result = await db.execute(
        select(UserSession).where(UserSession.user_id == user_id, UserSession.is_active == True)
    )
    for session in result.scalars().all():
        session.is_active = False
    await db.commit()

    logger.info(f"Admin {admin['user_id']} deactivated user {user_id}")
    return {"message": "User deactivated"}
