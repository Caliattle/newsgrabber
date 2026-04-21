import datetime

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.models.models import Article, Summary, Topic, UserTopic


@pytest_asyncio.fixture
async def seeded_digest(db_session: AsyncSession, seeded_user):
    """Seed articles and published summaries for today."""
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()

    # Set user topic preference
    db_session.add(UserTopic(user_id=seeded_user.id, topic_id=topic.id))

    article = Article(
        topic_id=topic.id,
        url="https://example.com/test-article",
        title="Test Tech Article",
        raw_content="This is a test article about technology.",
        source_name="Test Source",
    )
    db_session.add(article)
    await db_session.commit()
    await db_session.refresh(article)

    summary = Summary(
        article_id=article.id,
        summary_text="This is a summary of the test tech article. It covers important technology news.",
        top_source_url="https://example.com/test-article",
        is_published=True,
    )
    db_session.add(summary)
    await db_session.commit()

    return summary


@pytest.mark.asyncio
async def test_digest_returns_published_summaries(authed_client: AsyncClient, seeded_digest, db_session):
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total_count" in data
    assert len(data["items"]) >= 1
    item = data["items"][0]
    assert "summary_text" in item
    assert "top_source_url" in item
    assert "topic_id" in item
    assert "source_name" in item
    assert "created_at" in item


@pytest.mark.asyncio
async def test_digest_empty_when_no_published(authed_client: AsyncClient, db_session):
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    assert data == {"items": [], "total_count": 0}


@pytest.mark.asyncio
async def test_archive_search(authed_client: AsyncClient, seeded_digest):
    response = await authed_client.get("/archive", params={"keyword": "technology"})
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1
    assert "technology" in data["items"][0]["summary_text"].lower()


@pytest.mark.asyncio
async def test_archive_pagination(authed_client: AsyncClient, seeded_digest):
    response = await authed_client.get("/archive", params={"page": 1, "page_size": 10})
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)


@pytest.mark.asyncio
async def test_archive_filter_by_topic(authed_client: AsyncClient, seeded_digest, db_session):
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    response = await authed_client.get("/archive", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1

    # Filter by a topic with no articles
    politics = (await db_session.execute(select(Topic).where(Topic.name == "Politics"))).scalar_one()
    response = await authed_client.get("/archive", params={"topic_id": politics.id})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_archive_date_filter(authed_client: AsyncClient, seeded_digest):
    today = datetime.date.today().isoformat()
    response = await authed_client.get(
        "/archive", params={"date_from": today, "date_to": today}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_digest_unauthenticated(client: AsyncClient):
    response = await client.get("/digest", params={"topic_id": 1})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_archive_unauthenticated(client: AsyncClient):
    response = await client.get("/archive")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_digest_excludes_unpublished(authed_client: AsyncClient, db_session: AsyncSession, seeded_user):
    """Insert one published and one unpublished summary; only the published one is returned."""
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()

    # Set user topic preference
    db_session.add(UserTopic(user_id=seeded_user.id, topic_id=topic.id))

    # Published article/summary
    art1 = Article(
        topic_id=topic.id,
        url="https://example.com/published-article",
        title="Published Article",
        raw_content="Published content.",
        source_name="Test Source",
    )
    db_session.add(art1)
    await db_session.commit()
    await db_session.refresh(art1)

    sum1 = Summary(
        article_id=art1.id,
        summary_text="This is a published summary.",
        top_source_url="https://example.com/published-article",
        is_published=True,
    )
    db_session.add(sum1)

    # Unpublished article/summary
    art2 = Article(
        topic_id=topic.id,
        url="https://example.com/unpublished-article",
        title="Unpublished Article",
        raw_content="Unpublished content.",
        source_name="Test Source",
    )
    db_session.add(art2)
    await db_session.commit()
    await db_session.refresh(art2)

    sum2 = Summary(
        article_id=art2.id,
        summary_text="This is an unpublished summary.",
        top_source_url="https://example.com/unpublished-article",
        is_published=False,
    )
    db_session.add(sum2)
    await db_session.commit()

    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    data = response.json()
    texts = [item["summary_text"] for item in data["items"]]
    assert "This is a published summary." in texts
    assert "This is an unpublished summary." not in texts
