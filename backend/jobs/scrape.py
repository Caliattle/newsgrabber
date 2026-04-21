#!/usr/bin/env python3
"""Scrape job — runs all topic scrapers, inserts new articles, deduplicating by URL per day."""

import datetime
import logging
import sys

import pytz
from sqlalchemy import func, select, and_

from backend.config import APP_TIMEZONE, DATABASE_URL_SYNC
from backend.database import SyncSession
from backend.models.models import Article, Topic

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

TOPIC_SCRAPERS = {
    "Tech": "backend.scrapers.tech",
    "Politics": "backend.scrapers.politics",
    "Business": "backend.scrapers.business",
    "Sports": "backend.scrapers.sports",
    "Science": "backend.scrapers.science",
}

tz = pytz.timezone(APP_TIMEZONE)


def run():
    session = SyncSession()
    try:
        # Load topic name -> id mapping
        topics = {t.name: t.id for t in session.execute(select(Topic)).scalars().all()}
        now = datetime.datetime.now(tz)
        today_date = now.date()
        total_new = 0

        for topic_name, module_path in TOPIC_SCRAPERS.items():
            topic_id = topics.get(topic_name)
            if topic_id is None:
                logger.warning(f"Topic '{topic_name}' not found in database, skipping")
                continue

            try:
                import importlib
                mod = importlib.import_module(module_path)
                articles = mod.scrape()
                logger.info(f"[{topic_name}] Fetched {len(articles)} articles")
            except Exception as e:
                logger.error(f"[{topic_name}] Scraper failed: {e}")
                continue

            for art in articles:
                if not art.get("url"):
                    continue

                # Check for duplicate URL on the same calendar day
                existing = session.execute(
                    select(Article.id).where(
                        and_(
                            Article.url == art["url"],
                            func.date(Article.scraped_at) == today_date,
                        )
                    )
                ).scalar_one_or_none()

                if existing:
                    continue

                new_article = Article(
                    topic_id=topic_id,
                    url=art["url"],
                    title=art.get("title", "Untitled"),
                    raw_content=art.get("raw_content", ""),
                    source_name=art.get("source_name", "Unknown"),
                    published_date=art.get("published_date"),
                )
                session.add(new_article)
                total_new += 1

            session.commit()

        logger.info(f"Scrape complete. {total_new} new articles inserted.")
    except Exception as e:
        logger.error(f"Scrape job failed: {e}")
        session.rollback()
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    run()
