"""API key authentication middleware."""
import hashlib
from typing import Optional

from fastapi import Depends, HTTPException, status, Request, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.database import get_db

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def get_current_user_optional(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Optional[dict]:
    """Get current user from JWT if present, otherwise None."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header[7:]
    from backend.app.auth.jwt import decode_access_token
    payload = decode_access_token(token)
    if not payload:
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    from backend.app.auth.models import User
    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    user = result.scalar_one_or_none()
    if not user:
        return None

    return {
        "user_id": user.id,
        "email": user.email,
        "username": user.username,
        "role": payload.get("role", "user"),
    }


async def get_user_from_api_key(
    api_key: Optional[str] = Security(api_key_header),
    db: AsyncSession = Depends(get_db),
) -> Optional[dict]:
    """Validate API key and return user info. Returns None if no key provided."""
    if not api_key:
        return None

    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    from backend.app.auth.service import AuthService
    auth_service = AuthService(db)
    user_info = await auth_service.validate_api_key(key_hash)

    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": "Invalid API key"},
        )

    return user_info


async def require_api_key_or_jwt(
    credentials: Optional[dict] = Depends(get_user_from_api_key),
    bearer: Optional[dict] = Depends(get_current_user_optional),
) -> dict:
    """Require either API key or JWT token."""
    if credentials:
        return credentials
    if bearer:
        return bearer
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "AUTHENTICATION_ERROR", "message": "Authentication required"},
    )
