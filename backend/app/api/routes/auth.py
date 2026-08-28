"""Authentication API routes."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.auth.service import AuthService
from backend.app.db.database import get_db
from backend.app.core.logging import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class CreateAPIKeyRequest(BaseModel):
    name: str
    scopes: Optional[list[str]] = None


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    auth_service = AuthService(db)
    result = await auth_service.register(
        email=req.email,
        username=req.username,
        password=req.password,
        full_name=req.full_name,
    )
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "REGISTRATION_ERROR", "message": result["error"]},
        )
    return {"message": "Registration successful", "user": result["user"]}


@router.post("/login")
async def login(req: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Authenticate and receive an access token."""
    auth_service = AuthService(db)
    result = await auth_service.login(
        email=req.email,
        password=req.password,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_ERROR", "message": result["error"]},
        )
    return result


@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke current session."""
    auth_service = AuthService(db)
    await auth_service.logout(current_user["user_id"], current_user.get("token_jti"))
    return {"message": "Logged out successfully"}


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get current user profile."""
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(current_user["user_id"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "User not found"},
        )
    return user


@router.post("/api-keys")
async def create_api_key(
    req: CreateAPIKeyRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new API key."""
    auth_service = AuthService(db)
    result = await auth_service.create_api_key(
        user_id=current_user["user_id"],
        name=req.name,
        scopes=req.scopes,
    )
    return result


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke an API key."""
    auth_service = AuthService(db)
    success = await auth_service.revoke_api_key(current_user["user_id"], key_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "API key not found"},
        )
    return {"message": "API key revoked"}
