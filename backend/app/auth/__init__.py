"""Authentication and authorization module for AEVRIX Agent."""
from backend.app.auth.models import User, APIKey, Role, UserSession, AuditLog
from backend.app.auth.service import AuthService
from backend.app.auth.middleware import get_current_user, require_role, check_project_access
from backend.app.auth.password import hash_password, verify_password
from backend.app.auth.jwt import create_access_token, decode_access_token, generate_api_key
from backend.app.auth.api_key import get_user_from_api_key, require_api_key_or_jwt

__all__ = [
    "User", "APIKey", "Role", "UserSession", "AuditLog",
    "AuthService", "get_current_user", "require_role", "check_project_access",
    "hash_password", "verify_password",
    "create_access_token", "decode_access_token", "generate_api_key",
    "get_user_from_api_key", "require_api_key_or_jwt",
]
