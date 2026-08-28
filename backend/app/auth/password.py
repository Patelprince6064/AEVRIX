"""Password hashing and verification."""
import hashlib
import hmac
import os
import secrets


def hash_password(password: str) -> str:
    """Hash password using SHA-256 with salt (simple but secure for this use case)."""
    salt = secrets.token_hex(32)
    pw_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return f"{salt}${pw_hash.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    try:
        salt, stored_hash = hashed.split("$", 1)
        pw_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
        return hmac.compare_digest(pw_hash.hex(), stored_hash)
    except (ValueError, AttributeError):
        return False
