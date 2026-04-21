"""Tests for the summarize and publish jobs."""

import datetime
import json
from unittest.mock import patch, MagicMock

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.models import Article, Summary, Topic, UserTopic


@pytest_asyncio.fixture
async def seeded_article(db_session: AsyncSession):
    """Seed an unsummarized article."""
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    article = Article(
        topic_id=topic.id,
        url="https://example.com/unsummarized",
        title="Unsummarized Test Article",
        raw_content="This is an article that needs to be summarized about new tech.",
        source_name="Test Source",
    )
    db_session.add(article)
    await db_session.commit()
    await db_session.refresh(article)
    return article


@pytest_asyncio.fixture
async def seeded_unpublished_summary(db_session: AsyncSession):
    """Seed an article with an unpublished summary."""
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    article = Article(
        topic_id=topic.id,
        url="https://example.com/to-publish",
        title="Article to Publish",
        raw_content="Content here.",
        source_name="Test Source",
    )
    db_session.add(article)
    await db_session.commit()
    await db_session.refresh(article)

    summary = Summary(
        article_id=article.id,
        summary_text="A test summary that should be published.",
        top_source_url="https://example.com/to-publish",
        importance_score=7,
        is_published=False,
    )
    db_session.add(summary)
    await db_session.commit()
    await db_session.refresh(summary)
    return summary


@pytest.mark.asyncio
async def test_summarize_job_no_articles(sync_session_factory):
    """Test that summarize job exits cleanly when there are no unsummarized articles."""
    from backend.jobs.summarize import run as summarize_run

    # Should return without error when no articles exist
    summarize_run(session_factory=sync_session_factory)


@pytest.mark.asyncio
async def test_summarize_job_creates_summary(seeded_article, db_session: AsyncSession, sync_session_factory):
    """Test that summarize job calls Ollama via httpx and persists summary + importance_score."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "message": {
            "content": json.dumps({"summary": "This is a test summary of new tech.", "importance": 7})
        }
    }

    with patch("httpx.post", return_value=mock_response) as mock_post:
        from backend.jobs.summarize import run as summarize_run

        summarize_run(session_factory=sync_session_factory)

        # Verify httpx.post was called
        assert mock_post.called
        call_args = mock_post.call_args
        assert "/api/chat" in call_args[0][0]
        request_body = call_args[1]["json"]
        assert request_body["stream"] is False

    # Verify the summary was persisted with correct values
    result = await db_session.execute(
        select(Summary).where(Summary.article_id == seeded_article.id)
    )
    summary = result.scalar_one()
    assert summary.summary_text is not None
    assert summary.summary_text == "This is a test summary of new tech."
    assert summary.importance_score == 7


@pytest.mark.asyncio
async def test_summarize_job_json_parse_failure(seeded_article, db_session: AsyncSession, sync_session_factory):
    """Test that summarize job defaults importance_score to 5 when JSON parsing fails."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "message": {
            "content": "Here is a summary of the article about new tech developments."
        }
    }

    with patch("httpx.post", return_value=mock_response):
        from backend.jobs.summarize import run as summarize_run

        summarize_run(session_factory=sync_session_factory)

    # Verify the summary was persisted with default importance
    result = await db_session.execute(
        select(Summary).where(Summary.article_id == seeded_article.id)
    )
    summary = result.scalar_one()
    assert summary.summary_text is not None
    assert summary.importance_score == 5


@pytest.mark.asyncio
async def test_publish_job(seeded_unpublished_summary, db_session: AsyncSession, sync_session_factory):
    """Test that publish job marks summaries as published using real DB."""
    # Verify it's unpublished
    summary = (
        await db_session.execute(
            select(Summary).where(Summary.id == seeded_unpublished_summary.id)
        )
    ).scalar_one()
    assert summary.is_published is False

    # Run publish job against the real (SQLite) test DB
    from backend.jobs.publish import run as publish_run

    publish_run(session_factory=sync_session_factory)

    # Refresh and verify it's now published via sync session
    sync_session = sync_session_factory()
    from sqlalchemy import select as sync_select
    result = sync_session.execute(
        sync_select(Summary).where(Summary.id == seeded_unpublished_summary.id)
    )
    updated = result.scalar_one()
    assert updated.is_published is True
    sync_session.close()


@pytest.mark.asyncio
async def test_publish_job_noop_when_no_unpublished(sync_session_factory):
    """Test that publish job exits early when there are no unpublished summaries."""
    from backend.jobs.publish import run as publish_run

    # Should return without error and without updating anything
    publish_run(session_factory=sync_session_factory)


@pytest.mark.asyncio
async def test_publish_then_digest(
    seeded_unpublished_summary, authed_client, seeded_user, db_session: AsyncSession, sync_session_factory
):
    """Integration: publish job marks summaries published, then GET /digest returns them."""
    # Set user topic preference for the summary's topic
    topic = (await db_session.execute(select(Topic).where(Topic.name == "Tech"))).scalar_one()
    db_session.add(UserTopic(user_id=seeded_user.id, topic_id=topic.id))
    await db_session.commit()

    # Before publish: digest should not include unpublished summary
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    texts = [item["summary_text"] for item in response.json()["items"]]
    assert "A test summary that should be published." not in texts

    # Run publish job
    from backend.jobs.publish import run as publish_run

    publish_run(session_factory=sync_session_factory)

    # After publish: digest should include the now-published summary
    response = await authed_client.get("/digest", params={"topic_id": topic.id})
    assert response.status_code == 200
    texts = [item["summary_text"] for item in response.json()["items"]]
    assert "A test summary that should be published." in texts


@pytest.mark.asyncio
async def test_summarize_job_structure():
    """Test that summarize job module has the right structure."""
    from backend.jobs import summarize

    assert hasattr(summarize, "run")
    assert callable(summarize.run)
    assert hasattr(summarize, "SYSTEM_PROMPT")
    assert "2-3 sentence" in summarize.SYSTEM_PROMPT
    # Check that it uses Ollama config, not Anthropic
    from backend.config import OLLAMA_MODEL

    assert "llama" in OLLAMA_MODEL
