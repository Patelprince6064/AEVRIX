"""Pytest test configuration and fixtures."""
import asyncio
import os
import sys
from typing import AsyncGenerator
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Ensure workspace root is in python path
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from backend.app.core.config import get_settings
from backend.app.db.database import Base, get_db
from backend.app.main import app
from backend.app.auth.jwt import create_access_token
from backend.app.auth.service import AuthService

# Ensure testing environment for tests
get_settings().APP_ENV = "testing"

# Test In-Memory Database
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an isolated in-memory test database session for each test."""
    test_engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
    )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with session_factory() as session:
        # Initialize roles
        auth_service = AuthService(session)
        await auth_service.initialize_roles()
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an AsyncClient wired with the test DB session."""
    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def authenticated_client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an authenticated AsyncClient."""
    import secrets
    from datetime import datetime, timedelta, timezone
    
    # Register test user
    auth_service = AuthService(test_session)
    result = await auth_service.register(
        email="test@example.com",
        username="testuser",
        password="testpassword123",
        full_name="Test User",
    )
    user_id = result["user"]["id"]

    # Create token with a known JTI
    jti = secrets.token_hex(16)
    token = create_access_token(user_id, "test@example.com", "user", jti=jti)
    
    # Create a session record
    from backend.app.auth.models import UserSession
    session = UserSession(
        user_id=user_id,
        token_jti=jti,
        is_active=True,
        expires_at=datetime.now(tz=timezone.utc) + timedelta(hours=24),
    )
    test_session.add(session)
    await test_session.commit()

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": f"Bearer {token}"}) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def admin_client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an admin-authenticated AsyncClient."""
    # Register test admin
    auth_service = AuthService(test_session)
    result = await auth_service.register(
        email="admin@example.com",
        username="admin",
        password="adminpassword123",
        full_name="Admin User",
    )
    user_id = result["user"]["id"]

    # Update role to admin
    from backend.app.auth.models import User, Role
    from sqlalchemy import select
    result = await test_session.execute(select(Role).where(Role.name == "admin"))
    admin_role = result.scalar_one_or_none()
    if admin_role:
        result = await test_session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.role_id = admin_role.id
            await test_session.commit()

    # Create token
    token = create_access_token(user_id, "admin@example.com", "admin")

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": f"Bearer {token}"}) as ac:
        yield ac

    app.dependency_overrides.clear()
