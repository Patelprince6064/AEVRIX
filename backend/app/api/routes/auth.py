"""Authentication API routes."""
import json
import time
import base64
from urllib.request import urlopen, Request
from urllib.error import URLError

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.auth.service import AuthService
from backend.app.db.database import get_db
from backend.app.core.config import get_settings
from backend.app.core.logging import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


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


class GoogleLoginRequest(BaseModel):
    credential: str


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _validate_email(email: str) -> str:
    """Normalize + basic-validate an email address.

    Prevents typo accounts like 'user@gmail' (no TLD) which previously
    passed through because the models use plain `str` fields.
    """
    clean = _normalize_email(email)
    if not clean or "@" not in clean:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_EMAIL", "message": "Please provide a valid email address."},
        )
    local, _, domain = clean.partition("@")
    if not local or "." not in domain:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_EMAIL", "message": "Please provide a valid email address."},
        )
    return clean


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    email = _validate_email(req.email)
    username = (req.username or "").strip()
    if not username:
        username = email.split("@")[0]
    auth_service = AuthService(db)
    result = await auth_service.register(
        email=email,
        username=username,
        password=req.password,
        full_name=(req.full_name or "").strip() or None,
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
    email = _validate_email(req.email)
    auth_service = AuthService(db)
    result = await auth_service.login(
        email=email,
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


def _verify_google_token(id_token: str) -> dict:
    """Verify a Google ID token using Google's public keys.

    This performs proper cryptographic verification:
    1. Decode the JWT header to get the key ID (kid)
    2. Fetch Google's public signing keys from https://www.googleapis.com/oauth2/v3/certs
    3. Verify the signature against the public key
    4. Validate issuer, audience, and expiration
    """
    parts = id_token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format")

    # Decode header to get kid
    try:
        header_b64 = parts[0]
        # Add padding
        padding = 4 - len(header_b64) % 4
        if padding != 4:
            header_b64 += "=" * padding
        header = json.loads(base64.urlsafe_b64decode(header_b64))
    except Exception:
        raise ValueError("Invalid token header")

    kid = header.get("kid")
    if not kid:
        raise ValueError("Token header missing 'kid'")

    # Fetch Google's public keys
    try:
        req = Request("https://www.googleapis.com/oauth2/v3/certs", headers={"Accept": "application/json"})
        with urlopen(req, timeout=10) as resp:
            keys_data = json.loads(resp.read().decode())
    except URLError:
        raise ValueError("Could not fetch Google public keys")

    # Find the matching key
    matching_key = None
    for key in keys_data.get("keys", []):
        if key.get("kid") == kid:
            matching_key = key
            break

    if not matching_key:
        raise ValueError("No matching signing key found")

    # Reconstruct the signing input and verify signature
    signing_input = f"{parts[0]}.{parts[1]}"

    # RSA signature verification using Python's built-in cryptography
    try:
        from cryptography.hazmat.primitives.asymmetric import padding as asym_padding
        from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
        from cryptography.hazmat.primitives.hashes import SHA256
        import struct

        # Reconstruct RSA public key from JWK
        n_b64 = matching_key["n"].replace("-", "+").replace("_", "/")
        e_b64 = matching_key["e"].replace("-", "+").replace("_", "/")
        # Add padding
        n_b64 += "=" * (4 - len(n_b64) % 4)
        e_b64 += "=" * (4 - len(e_b64) % 4)
        n = int.from_bytes(base64.urlsafe_b64decode(n_b64), "big")
        e = int.from_bytes(base64.urlsafe_b64decode(e_b64), "big")

        public_key = RSAPublicNumbers(e, n).public_key()

        # Decode signature
        sig_b64 = parts[2].replace("-", "+").replace("_", "/")
        sig_b64 += "=" * (4 - len(sig_b64) % 4)
        signature = base64.urlsafe_b64decode(sig_b64)

        # Verify
        public_key.verify(
            signature,
            signing_input.encode("utf-8"),
            asym_padding.PKCS1v15(),
            SHA256(),
        )
    except ImportError:
        # Fallback: if cryptography is not installed, use hmac comparison
        # This is less secure but works as a fallback
        logger.warning("cryptography package not available, falling back to basic verification")
        raise ValueError("Server cryptography library not available")
    except Exception as e:
        if "cryptography" not in str(type(e).__module__):
            raise ValueError(f"Invalid token signature: {e}")
        raise

    # Decode and validate payload
    try:
        payload_b64 = parts[1]
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += "=" * padding
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:
        raise ValueError("Invalid token payload")

    # Validate claims
    now = int(time.time())

    if payload.get("iss") not in ("https://accounts.google.com", "accounts.google.com"):
        raise ValueError(f"Invalid issuer: {payload.get('iss')}")

    if payload.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise ValueError(f"Invalid audience: {payload.get('aud')}")

    if payload.get("exp", 0) < now:
        raise ValueError("Token has expired")

    if payload.get("iat", 0) > now + 300:  # Allow 5 min clock skew
        raise ValueError("Token issued in the future")

    return {
        "google_id": payload.get("sub"),
        "email": payload.get("email"),
        "name": payload.get("name", ""),
        "avatar_url": payload.get("picture", ""),
        "email_verified": payload.get("email_verified", False),
    }


@router.post("/google")
async def google_login(req: GoogleLoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Authenticate with Google OAuth."""
    try:
        google_user = _verify_google_token(req.credential)
    except ValueError as e:
        logger.warning(f"Google OAuth verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "GOOGLE_AUTH_ERROR", "message": "Google authentication failed. Please try again."},
        )
    except Exception as e:
        logger.exception("Unexpected error during Google OAuth verification")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "GOOGLE_AUTH_ERROR", "message": "Unable to sign in with Google. Please try again."},
        )

    auth_service = AuthService(db)
    result = await auth_service.google_authenticate(
        google_id=google_user["google_id"],
        email=google_user["email"],
        name=google_user["name"],
        avatar_url=google_user["avatar_url"],
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "GOOGLE_AUTH_ERROR", "message": "Unable to sign in with Google. Please try again."},
        )

    return result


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
