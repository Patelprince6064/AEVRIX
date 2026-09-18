"""Authentication middleware and dependencies."""
from typing import Optional

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.jwt import decode_access_token
from backend.app.auth.models import User, UserSession, Role
from backend.app.db.database import get_db
from backend.app.core.logging import logger

from backend.app.core.config import get_settings

settings = get_settings()
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current authenticated user from JWT token."""
    if not credentials:
        if settings.APP_ENV == "development":
            # In development, find or create the default user so guest/unauthenticated flows work
            result = await db.execute(select(User).where(User.email == "guest@nova.local"))
            guest_user = result.scalar_one_or_none()
            if not guest_user:
                result = await db.execute(select(User).where(User.is_active == True))
                guest_user = result.scalars().first()
            if not guest_user:
                from backend.app.auth.service import AuthService
                auth_service = AuthService(db)
                await auth_service.initialize_roles()
                import secrets as _secrets
                res = await auth_service.register(
                    email="guest@nova.local",
                    username="guest_user",
                    password=_secrets.token_urlsafe(32),
                    full_name="Guest User",
                )
                if res.get("success"):
                    return {
                        "user_id": res["user"]["id"],
                        "email": "guest@nova.local",
                        "username": "guest_user",
                        "role": "user",
                        "token_jti": "guest_session",
                    }
            if guest_user:
                return {
                    "user_id": guest_user.id,
                    "email": guest_user.email,
                    "username": guest_user.username,
                    "role": "user",
                    "token_jti": "guest_session",
                }

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": "Not authenticated"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    if not payload:
        if settings.APP_ENV == "development":
            result = await db.execute(select(User).where(User.email == "guest@nova.local"))
            dev_user = result.scalar_one_or_none() or (await db.execute(select(User).where(User.is_active == True))).scalars().first()
            if dev_user:
                logger.warning("Invalid or expired token in development mode; falling back to dev user %s", dev_user.username)
                return {
                    "user_id": dev_user.id,
                    "email": dev_user.email,
                    "username": dev_user.username,
                    "role": "user",
                    "token_jti": "guest_session",
                }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": "Invalid or expired token"},
        )

    user_id = payload.get("sub")
    if not user_id:
        if settings.APP_ENV == "development":
            result = await db.execute(select(User).where(User.is_active == True))
            dev_user = result.scalars().first()
            if dev_user:
                return {
                    "user_id": dev_user.id,
                    "email": dev_user.email,
                    "username": dev_user.username,
                    "role": "user",
                    "token_jti": "guest_session",
                }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": "Invalid token payload"},
        )

    # Check if session is revoked
    jti = payload.get("jti")
    session_valid = True
    if jti:
        result = await db.execute(
            select(UserSession).where(
                UserSession.token_jti == jti,
                UserSession.is_active == True,
            )
        )
        session = result.scalar_one_or_none()
        if not session:
            session_valid = False

    # Check if user exists and is active
    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    user = result.scalar_one_or_none()

    # Fallback lookup by email if user ID changed across databases
    if not user and payload.get("email"):
        result = await db.execute(select(User).where(User.email == payload.get("email"), User.is_active == True))
        user = result.scalar_one_or_none()

    if not session_valid:
        if settings.APP_ENV == "development" and user:
            logger.warning("Session revoked for user %s, falling back to guest in dev mode", user_id)
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "AUTHENTICATION_ERROR", "message": "Session revoked"},
            )

    if not user:
        if settings.APP_ENV == "development":
            result = await db.execute(select(User).where(User.is_active == True))
            dev_user = result.scalars().first()
            if dev_user:
                logger.warning("User %s not found in dev mode, falling back to %s", user_id, dev_user.username)
                return {
                    "user_id": dev_user.id,
                    "email": dev_user.email,
                    "username": dev_user.username,
                    "role": payload.get("role", "user"),
                    "token_jti": jti or "guest_session",
                }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": "User not found or inactive"},
        )

    return {
        "user_id": user.id,
        "email": user.email,
        "username": user.username,
        "role": payload.get("role", "user"),
        "token_jti": jti,
    }


async def require_role(required_role: str):
    """Dependency factory for role-based access control."""
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role", "user")
        if user_role == "super_admin":
            return current_user
        if required_role == "admin" and user_role not in ("admin", "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "AUTHORIZATION_ERROR", "message": "Admin access required"},
            )
        if required_role == "user" and user_role not in ("user", "admin", "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "AUTHORIZATION_ERROR", "message": "Insufficient permissions"},
            )
        return current_user
    return role_checker


async def check_project_access(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Check if user has access to a project."""
    from backend.app.db.models import ProjectDB

    result = await db.execute(
        select(ProjectDB).where(ProjectDB.id == project_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Project not found"},
        )

    if project.owner_id != current_user["user_id"] and current_user.get("role") not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "AUTHORIZATION_ERROR", "message": "Access denied to this project"},
        )

    return {**current_user, "project_id": project_id}
