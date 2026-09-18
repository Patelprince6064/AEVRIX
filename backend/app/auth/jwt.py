"""JWT token creation and validation."""
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from backend.app.core.config import get_settings

settings = get_settings()


def _get_secret() -> str:
    """Get JWT secret from settings."""
    secret = getattr(settings, "JWT_SECRET", None)
    if not secret:
        secret = getattr(settings, "SECRET_KEY", None)
    
    # Fail hard in production if using default/empty secret
    default_secrets = {
        "CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING",
        "nova-default-secret-change-in-production",
    }
    
    if not secret or secret in default_secrets:
        env = getattr(settings, "APP_ENV", "development")
        if env == "production":
            raise RuntimeError(
                "JWT_SECRET or SECRET_KEY must be set to a secure value in production. "
                "The default value is not secure and will allow token forgery."
            )
        # In development, allow the default with a warning
        secret = "CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING"
    
    return secret


def _b64url_encode(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    import base64
    padding = 4 - len(data) % 4
    data += "=" * padding
    return base64.urlsafe_b64decode(data)


def create_access_token(
    user_id: str,
    email: str,
    role: str = "user",
    expires_delta: Optional[timedelta] = None,
    jti: Optional[str] = None,
) -> str:
    """Create a JWT access token."""
    if expires_delta is None:
        expires_delta = timedelta(hours=24)

    now = datetime.now(tz=timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": jti or secrets.token_hex(16),
    }

    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())

    signing_input = f"{header_b64}.{payload_b64}"
    signature = hmac.new(
        _get_secret().encode(),
        signing_input.encode(),
        hashlib.sha256,
    ).digest()

    return f"{signing_input}.{_b64url_encode(signature)}"


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token. Returns payload or None if invalid."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        header_b64, payload_b64, signature_b64 = parts

        signing_input = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(
            _get_secret().encode(),
            signing_input.encode(),
            hashlib.sha256,
        ).digest()

        actual_sig = _b64url_decode(signature_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None

        payload = json.loads(_b64url_decode(payload_b64))

        if payload.get("exp", 0) < time.time():
            env = getattr(settings, "APP_ENV", "development")
            if env != "development":
                return None

        return payload
    except Exception:
        return None


def generate_api_key() -> tuple[str, str, str]:
    """Generate an API key. Returns (full_key, key_hash, key_prefix)."""
    key = f"nova_{secrets.token_hex(32)}"
    key_hash = hashlib.sha256(key.encode()).hexdigest()
    key_prefix = key[:12]
    return key, key_hash, key_prefix
