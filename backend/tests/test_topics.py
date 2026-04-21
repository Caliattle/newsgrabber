import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_topics(client: AsyncClient):
    response = await client.get("/topics")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5
    names = {t["name"] for t in data}
    assert names == {"Tech", "Politics", "Business", "Sports", "Science"}
    for t in data:
        assert "id" in t
        assert "name" in t


@pytest.mark.asyncio
async def test_save_and_get_user_topics(authed_client: AsyncClient):
    # Get topics to find IDs
    topics_resp = await authed_client.get("/topics")
    topics = topics_resp.json()
    tech_id = next(t["id"] for t in topics if t["name"] == "Tech")
    science_id = next(t["id"] for t in topics if t["name"] == "Science")

    # Save preferences
    resp = await authed_client.post(
        "/user/topics",
        json={"topic_ids": [tech_id, science_id]},
    )
    assert resp.status_code == 200

    # Verify preferences
    resp = await authed_client.get("/user/topics")
    assert resp.status_code == 200
    saved = resp.json()
    saved_names = {t["name"] for t in saved}
    assert saved_names == {"Tech", "Science"}


@pytest.mark.asyncio
async def test_save_topics_unauthenticated(client: AsyncClient):
    resp = await client.post("/user/topics", json={"topic_ids": [1, 2]})
    assert resp.status_code == 401
