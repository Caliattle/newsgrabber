#!/usr/bin/env python3
"""Summarization job — summarizes unsummarized articles using Ollama (Llama 3.2 3B)."""

import datetime
import json
import logging
import sys

import httpx
import pytz

from backend.config import APP_TIMEZONE, OLLAMA_BASE_URL, OLLAMA_MODEL
from backend.database import SyncSession
from backend.models.models import Article, Summary, Topic

from sqlalchemy import and_, select
from sqlalchemy.orm import joinedload

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

tz = pytz.timezone(APP_TIMEZONE)

SYSTEM_PROMPT = """You are a concise news summarizer and importance scorer. Given a news article title, content, and its topic, produce a JSON response with exactly two fields:
1. "summary": A 2-3 sentence summary of the key points.
2. "importance": An integer from 1-10 rating the article's importance within its topic.

Importance scale:
- 8-10: Breaking news, major events, significant impact
- 5-7: Notable developments, interesting updates
- 1-4: Routine news, minor updates

Respond ONLY with valid JSON in this exact format, no other text:
{"summary": "Your 2-3 sentence summary here.", "importance": N}"""


def run(session_factory=None):
    session = (session_factory or SyncSession)()
    try:
        now = datetime.datetime.now(tz)
        cutoff = now - datetime.timedelta(hours=24)

        # Find articles with no summary, scraped in the past 24 hours
        result = session.execute(
            select(Article)
            .outerjoin(Summary, Article.id == Summary.article_id)
            .join(Topic, Article.topic_id == Topic.id)
            .options(joinedload(Article.topic))
            .where(
                and_(
                    Summary.id.is_(None),
                    Article.scraped_at >= cutoff,
                )
            )
        )
        articles = result.scalars().unique().all()
        logger.info(f"Found {len(articles)} unsummarized articles")

        if not articles:
            logger.info("No unsummarized articles found. Exiting.")
            return

        success_count = 0
        for article in articles:
            try:
                topic_name = article.topic.name if article.topic else "General"
                user_message = (
                    f"Topic: {topic_name}\n"
                    f"Title: {article.title}\n"
                    f"Content: {article.raw_content or article.title}"
                )

                response = httpx.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_message},
                        ],
                        "stream": False,
                    },
                    timeout=120.0,
                )
                response.raise_for_status()

                response_data = response.json()
                content = response_data["message"]["content"]

                # Parse the JSON response from Ollama
                summary_text = ""
                importance_score = 5  # default fallback

                try:
                    parsed = json.loads(content)
                    summary_text = parsed.get("summary", "")
                    importance_score = int(parsed.get("importance", 5))
                    # Clamp importance to 1-10
                    importance_score = max(1, min(10, importance_score))
                except (json.JSONDecodeError, ValueError, TypeError):
                    logger.warning(
                        f"Failed to parse JSON from Ollama for article {article.id}, "
                        f"using raw content as summary with default importance"
                    )
                    summary_text = content.strip()
                    importance_score = 5

                if not summary_text:
                    summary_text = content.strip() if content else article.title

                new_summary = Summary(
                    article_id=article.id,
                    summary_text=summary_text,
                    top_source_url=article.url,
                    importance_score=importance_score,
                    is_published=False,
                )
                session.add(new_summary)
                session.commit()
                success_count += 1
                logger.info(
                    f"Summarized (importance={importance_score}): {article.title[:60]}..."
                )
            except Exception as e:
                logger.error(f"Failed to summarize article {article.id}: {e}")
                session.rollback()
                continue

        logger.info(
            f"Summarization complete. {success_count}/{len(articles)} articles summarized."
        )
    except Exception as e:
        logger.error(f"Summarize job failed: {e}")
        session.rollback()
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    run()
