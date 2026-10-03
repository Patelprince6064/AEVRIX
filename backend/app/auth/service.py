"""Authentication service for user management."""
import json
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.jwt import create_access_token, decode_access_token, generate_api_key
from backend.app.auth.models import APIKey, AuditLog, User, UserSession, Role
from backend.app.auth.password import hash_password, verify_password
from backend.app.core.logging import logger


class AuthService:
    """Authentication and user management service."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def initialize_roles(self):
        """Create default roles if they don't exist."""
        roles = [
            ("user", "Standard user", '["chat", "projects", "tasks", "files", "memory", "workflows"]'),
            ("admin", "Administrator", '["chat", "projects", "tasks", "files", "memory", "workflows", "admin", "users", "system"]'),
            ("super_admin", "Super Administrator", '["*"]'),
        ]
        for name, desc, perms in roles:
            result = await self.session.execute(select(Role).where(Role.name == name))
            if not result.scalar_one_or_none():
                role = Role(name=name, description=desc, permissions=perms)
                self.session.add(role)
        await self.session.commit()

    async def register(
        self, email: str, username: str, password: str, full_name: Optional[str] = None
    ) -> dict:
        """Register a new user."""
        email = (email or "").strip().lower()
        username = (username or "").strip()
        # Check if email already exists
        result = await self.session.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            return {"success": False, "error": "Email already registered"}

        # Check if username already exists
        result = await self.session.execute(select(User).where(User.username == username))
        if result.scalar_one_or_none():
            return {"success": False, "error": "Username already taken"}

        # Get default role
        result = await self.session.execute(select(Role).where(Role.name == "user"))
        role = result.scalar_one_or_none()
        if not role:
            await self.initialize_roles()
            result = await self.session.execute(select(Role).where(Role.name == "user"))
            role = result.scalar_one_or_none()

        user = User(
            email=email,
            username=username,
            hashed_password=hash_password(password),
            full_name=full_name,
            role_id=role.id,
            is_active=True,
            is_verified=False,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)

        # Create default project for user
        from backend.app.db.models import ProjectDB
        project = ProjectDB(
            owner_id=user.id,
            name="Default Project",
            description="Auto-created default project",
            status="active",
        )
        self.session.add(project)
        await self.session.commit()

        logger.info(f"New user registered: {email} (ID: {user.id})")
        return {
            "success": True,
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": role.name,
            },
        }

    async def login(self, email: str, password: str, ip_address: str = None, user_agent: str = None) -> dict:
        """Authenticate user and return tokens."""
        email = (email or "").strip().lower()
        result = await self.session.execute(
            select(User).where(User.email == email, User.is_active == True)
        )
        user = result.scalar_one_or_none()

        if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
            await self._log_audit(None, "login_failed", ip_address=ip_address, success=False)
            return {"success": False, "error": "Invalid email or password"}

        return await self._create_session(user, ip_address, user_agent)

    async def logout(self, user_id: str, token_jti: str = None):
        """Revoke user session."""
        if token_jti:
            result = await self.session.execute(
                select(UserSession).where(UserSession.token_jti == token_jti)
            )
            session = result.scalar_one_or_none()
            if session:
                session.is_active = False
                await self.session.commit()

        await self._log_audit(user_id, "logout", success=True)

    async def create_api_key(self, user_id: str, name: str, scopes: list[str] = None) -> dict:
        """Create a new API key."""
        full_key, key_hash, key_prefix = generate_api_key()

        api_key = APIKey(
            user_id=user_id,
            name=name,
            key_hash=key_hash,
            key_prefix=key_prefix,
            scopes=json.dumps(scopes or ["chat"]),
            is_active=True,
        )
        self.session.add(api_key)
        await self.session.commit()
        await self.session.refresh(api_key)

        await self._log_audit(user_id, "create_api_key", resource_type="api_key", resource_id=api_key.id)

        return {
            "success": True,
            "key": full_key,
            "key_id": api_key.id,
            "name": name,
            "prefix": key_prefix,
        }

    async def revoke_api_key(self, user_id: str, key_id: str) -> bool:
        """Revoke an API key."""
        result = await self.session.execute(
            select(APIKey).where(APIKey.id == key_id, APIKey.user_id == user_id)
        )
        api_key = result.scalar_one_or_none()
        if not api_key:
            return False

        api_key.is_active = False
        await self.session.commit()
        await self._log_audit(user_id, "revoke_api_key", resource_type="api_key", resource_id=key_id)
        return True

    async def validate_api_key(self, key_hash: str) -> Optional[dict]:
        """Validate an API key and return user info."""
        result = await self.session.execute(
            select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
        )
        api_key = result.scalar_one_or_none()
        if not api_key:
            return None

        if api_key.expires_at and api_key.expires_at < datetime.now(tz=timezone.utc):
            return None

        # Update last used
        api_key.last_used_at = datetime.now(tz=timezone.utc)
        await self.session.commit()

        # Get user
        result = await self.session.execute(select(User).where(User.id == api_key.user_id))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            return None

        result = await self.session.execute(select(Role).where(Role.id == user.role_id))
        role = result.scalar_one_or_none()

        return {
            "user_id": user.id,
            "email": user.email,
            "username": user.username,
            "role": role.name if role else "user",
            "scopes": json.loads(api_key.scopes),
        }

    async def get_user_by_id(self, user_id: str) -> Optional[dict]:
        """Get user by ID."""
        result = await self.session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return None

        result = await self.session.execute(select(Role).where(Role.id == user.role_id))
        role = result.scalar_one_or_none()

        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "role": role.name if role else "user",
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }

    async def google_authenticate(
        self, google_id: str, email: str, name: str, avatar_url: str = None,
        ip_address: str = None, user_agent: str = None,
    ) -> dict:
        """Authenticate or register a user via Google OAuth.

        Handles account linking: if an email/password account exists with the
        same email, the Google identity is linked to it rather than creating
        a duplicate account.
        """
        email = (email or "").strip().lower()
        # 1. Check if user already linked this Google account
        result = await self.session.execute(
            select(User).where(User.google_id == google_id)
        )
        user = result.scalar_one_or_none()

        if user:
            # Existing Google user — update profile info and log in
            user.full_name = user.full_name or name
            user.avatar_url = user.avatar_url or avatar_url
            user.last_login_at = datetime.now(tz=timezone.utc)
            await self.session.commit()
            return await self._create_session(user, ip_address, user_agent)

        # 2. Check if an email/password account exists with this email
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            # Link Google identity to existing account (account linking)
            existing_user.google_id = google_id
            existing_user.provider = "google" if existing_user.provider == "email" else existing_user.provider
            existing_user.avatar_url = existing_user.avatar_url or avatar_url
            existing_user.full_name = existing_user.full_name or name
            existing_user.is_verified = True
            existing_user.last_login_at = datetime.now(tz=timezone.utc)
            await self.session.commit()
            return await self._create_session(existing_user, ip_address, user_agent)

        # 3. New Google user — create account
        # Get default role
        result = await self.session.execute(select(Role).where(Role.name == "user"))
        role = result.scalar_one_or_none()
        if not role:
            await self.initialize_roles()
            result = await self.session.execute(select(Role).where(Role.name == "user"))
            role = result.scalar_one_or_none()

        # Generate unique username from email
        base_username = email.split("@")[0]
        username = base_username
        counter = 1
        while True:
            result = await self.session.execute(
                select(User).where(User.username == username)
            )
            if not result.scalar_one_or_none():
                break
            username = f"{base_username}{counter}"
            counter += 1

        user = User(
            email=email,
            username=username,
            hashed_password=None,
            full_name=name,
            role_id=role.id,
            is_active=True,
            is_verified=True,
            provider="google",
            google_id=google_id,
            avatar_url=avatar_url,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)

        # Create default project for user
        from backend.app.db.models import ProjectDB
        project = ProjectDB(
            owner_id=user.id,
            name="Default Project",
            description="Auto-created default project",
            status="active",
        )
        self.session.add(project)
        await self.session.commit()

        logger.info(f"New Google user registered: {email} (ID: {user.id})")
        return await self._create_session(user, ip_address, user_agent)

    async def _create_session(self, user: User, ip_address: str = None, user_agent: str = None) -> dict:
        """Create a session and return login result for an existing user."""
        import secrets

        # Get role
        result = await self.session.execute(select(Role).where(Role.id == user.role_id))
        role = result.scalar_one_or_none()
        role_name = role.name if role else "user"

        # Create session
        jti = secrets.token_hex(16)
        expires_at = datetime.now(tz=timezone.utc) + timedelta(hours=24)

        session = UserSession(
            user_id=user.id,
            token_jti=jti,
            ip_address=ip_address,
            user_agent=user_agent,
            is_active=True,
            expires_at=expires_at,
        )
        self.session.add(session)

        user.last_login_at = datetime.now(tz=timezone.utc)
        await self.session.commit()

        token = create_access_token(user.id, user.email, role_name, jti=jti)

        await self._log_audit(user.id, "login", ip_address=ip_address, success=True)

        return {
            "success": True,
            "token": token,
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": role_name,
                "avatar_url": user.avatar_url,
                "provider": user.provider,
            },
        }

    async def _log_audit(self, user_id, action, ip_address=None, resource_type=None, resource_id=None, success=True):
        """Log an audit event."""
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            success=success,
        )
        self.session.add(log)
        try:
            await self.session.commit()
        except Exception:
            await self.session.rollback()
