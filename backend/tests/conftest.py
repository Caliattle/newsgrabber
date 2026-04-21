import asyncio
import datetime
import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from httpx import AsyncClient, ASGITransport

# Set test database URL before importing app modules
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"
os.environ["DATABASE_URL_SYNC"] = "sqlite:///test.db"
os.environ["JWT_SECRET"] = "test-secret"

from backend.models.base import Base
from backend.models.models import User, Topic, Article, Summary, UserTopic
from backend.auth import hash_password
from backend.main import app
from backend.database import get_db

# Test engine using SQLite for simplicity
TEST_DATABASE_URL = "sqlite+aiosqlite:///test.db"
TEST_DATABASE_URL_SYNC = "sqlite:///test.db"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
test_sync_engine = create_engine(TEST_DATABASE_URL_SYNC, echo=False)
test_sync_session_factory = sessionmaker(test_sync_engine)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create all tables before each test, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create tables for the sync engine too (used by jobs)
    Base.metadata.create_all(bind=test_sync_engine, checkfirst=True)

    # Seed topics
    async with test_session_factory() as session:
        # Check if topics exist
        result = await session.execute(text("SELECT count(*) FROM topics"))
        count = result.scalar()
        if count == 0:
            for name in ["Tech", "Politics", "Business", "Sports", "Science"]:
                session.add(Topic(name=name))
            await session.commit()

    yield

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    # Dispose sync engine so it doesn't hold stale connections
    test_sync_engine.dispose()

    # Clean up test db file
    import os
    if os.path.exists("test.db"):
        os.remove("test.db")


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session


@pytest.fixture
def sync_session_factory():
    """Provide sync session factory for job tests."""
    return test_sync_session_factory


@pytest_asyncio.fixture
async def seeded_user(db_session: AsyncSession) -> User:
    """Create a test user with password 'testpass'."""
    user = User(
        username="testuser",
        hashed_password=hash_password("testpass"),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def authed_client(client: AsyncClient, seeded_user: User) -> AsyncClient:
    """Client that is already logged in."""
    response = await client.post(
        "/auth/login",
        json={"username": "testuser", "password": "testpass", "remember_me": False},
    )
    assert response.status_code == 200
    # The cookie is auto-stored on the client
    return client
