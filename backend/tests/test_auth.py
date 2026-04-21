import datetime

import jwt
import pytest
import pytest_asyncio
from httpx import AsyncClient

from backend.config import JWT_SECRET, JWT_ALGORITHM


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, seeded_user):
    response = await client.post(
        "/auth/login",
        json={"username": "testuser", "password": "testpass", "remember_me": False},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert "session_token" in response.cookies


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient, seeded_user):
    response = await client.post(
        "/auth/login",
        json={"username": "testuser", "password": "wrongpass"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    response = await client.post(
        "/auth/login",
        json={"username": "nouser", "password": "pass"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout(authed_client: AsyncClient):
    response = await authed_client.post("/auth/logout")
    assert response.status_code == 200
    # Cookie should be cleared
    assert response.json()["message"] == "Logged out"


@pytest.mark.asyncio
async def test_me_authenticated(authed_client: AsyncClient):
    response = await authed_client.get("/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"


@pytest.mark.asyncio
async def test_me_unauthenticated(client: AsyncClient):
    response = await client.get("/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_remember_me_ttl(client: AsyncClient, seeded_user):
    # With remember_me=true
    response = await client.post(
        "/auth/login",
        json={"username": "testuser", "password": "testpass", "remember_me": True},
    )
    assert response.status_code == 200
    token = response.cookies.get("session_token")
    assert token
    payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    ttl = payload["exp"] - payload["iat"]
    assert ttl >= 30 * 86400  # at least 30 days


@pytest.mark.asyncio
async def test_short_ttl_without_remember_me(client: AsyncClient, seeded_user):
    response = await client.post(
        "/auth/login",
        json={"username": "testuser", "password": "testpass", "remember_me": False},
    )
    assert response.status_code == 200
    token = response.cookies.get("session_token")
    assert token
    payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    ttl = payload["exp"] - payload["iat"]
    assert ttl <= 24 * 3600  # at most 24 hours
