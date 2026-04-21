import datetime

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.models.models import Article, Summary, Topic, UserTopic


@pytest_asyncio.fixture
async def seeded_topic_with_articles(db_session: AsyncSession, seeded_user):
    """Seed 15 articles with published summaries for the Tech topic."""
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()

    # Set user topic preference
    db_session.add(UserTopic(user_id=seeded_user.id, topic_id=topic.id))
    await db_session.commit()

    for i in range(15):
        article = Article(
            topic_id=topic.id,
            url=f"https://example.com/article-{i}",
            title=f"Article {i}",
            raw_content=f"Content for article {i}.",
            source_name=f"Source {i}",
        )
        db_session.add(article)
        await db_session.commit()
        await db_session.refresh(article)

        summary = Summary(
            article_id=article.id,
            summary_text=f"Summary for article {i}.",
            top_source_url=f"https://example.com/article-{i}",
            importance_score=15 - i,  # Descending importance
            is_published=True,
        )
        db_session.add(summary)
        await db_session.commit()

    return topic


@pytest.mark.asyncio
async def test_digest_requires_topic_id(authed_client: AsyncClient):
    """GET /digest without topic_id returns 422."""
    response = await authed_client.get("/digest")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_digest_topic_filter(authed_client: AsyncClient, seeded_topic_with_articles, db_session):
    """GET /digest?topic_id=<id> returns only summaries for that topic."""
    topic = seeded_topic_with_articles
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 15
    assert len(data["items"]) == 10  # default limit
    for item in data["items"]:
        assert item["topic_id"] == topic.id


@pytest.mark.asyncio
async def test_digest_empty_topic(authed_client: AsyncClient, seeded_topic_with_articles, db_session):
    """GET /digest with a topic that has no summaries returns empty result."""
    politics = (await db_session.execute(select(Topic).where(Topic.name == "Politics"))).scalar_one()
    response = await authed_client.get("/digest", params={"topic_id": politics.id})
    assert response.status_code == 200
    data = response.json()
    assert data == {"items": [], "total_count": 0}


@pytest.mark.asyncio
async def test_digest_limit_offset(authed_client: AsyncClient, seeded_topic_with_articles):
    """Limit and offset correctly paginate results."""
    topic = seeded_topic_with_articles

    # First page
    r1 = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 5, "offset": 0})
    assert r1.status_code == 200
    d1 = r1.json()
    assert len(d1["items"]) == 5
    assert d1["total_count"] == 15

    # Second page
    r2 = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 5, "offset": 5})
    assert r2.status_code == 200
    d2 = r2.json()
    assert len(d2["items"]) == 5

    # No overlapping IDs
    ids1 = {item["id"] for item in d1["items"]}
    ids2 = {item["id"] for item in d2["items"]}
    assert ids1.isdisjoint(ids2)


@pytest.mark.asyncio
async def test_digest_limit_exceeds_max(authed_client: AsyncClient, seeded_topic_with_articles):
    """limit > 100 returns 422."""
    topic = seeded_topic_with_articles
    response = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 101})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_digest_default_limit_is_10(authed_client: AsyncClient, seeded_topic_with_articles):
    """Default limit is 10."""
    topic = seeded_topic_with_articles
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 10


@pytest.mark.asyncio
async def test_digest_default_offset_is_0(authed_client: AsyncClient, seeded_topic_with_articles):
    """Default offset is 0 (same results as explicit offset=0)."""
    topic = seeded_topic_with_articles
    r1 = await authed_client.get("/digest", params={"topic_id": topic.id})
    r2 = await authed_client.get("/digest", params={"topic_id": topic.id, "offset": 0})
    assert r1.json() == r2.json()


@pytest.mark.asyncio
async def test_digest_source_name_present(authed_client: AsyncClient, seeded_topic_with_articles):
    """Every item in the response has a non-null source_name."""
    topic = seeded_topic_with_articles
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    data = response.json()
    for item in data["items"]:
        assert "source_name" in item
        assert item["source_name"] is not None
        assert isinstance(item["source_name"], str)


@pytest.mark.asyncio
async def test_digest_ordered_by_importance(authed_client: AsyncClient, seeded_topic_with_articles):
    """Items are ordered by importance_score DESC."""
    topic = seeded_topic_with_articles
    response = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 15})
    data = response.json()
    scores = [item["importance_score"] for item in data["items"]]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_digest_total_count_accurate(authed_client: AsyncClient, seeded_topic_with_articles):
    """total_count reflects all available rows regardless of limit/offset."""
    topic = seeded_topic_with_articles
    r1 = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 5, "offset": 0})
    r2 = await authed_client.get("/digest", params={"topic_id": topic.id, "limit": 5, "offset": 10})
    assert r1.json()["total_count"] == 15
    assert r2.json()["total_count"] == 15
