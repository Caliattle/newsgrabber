#!/usr/bin/env python3
"""Publish job — marks all current-day summaries as published."""

import datetime
import logging
import sys

import pytz
from sqlalchemy import and_, func, select, update

from backend.config import APP_TIMEZONE
from backend.database import SyncSession
from backend.models.models import Summary

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

tz = pytz.timezone(APP_TIMEZONE)


def run(session_factory=None):
    session = (session_factory or SyncSession)()
    try:
        now = datetime.datetime.now(tz)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # Check if there are any unpublished summaries before proceeding
        count_result = session.execute(
            select(func.count(Summary.id)).where(
                and_(
                    Summary.created_at >= today_start,
                    Summary.is_published == False,
                )
            )
        )
        unpublished_count = count_result.scalar() or 0
        if unpublished_count == 0:
            logger.info("No unpublished summaries found. Exiting.")
            return

        result = session.execute(
            update(Summary)
            .where(
                and_(
                    Summary.created_at >= today_start,
                    Summary.is_published == False,
                )
            )
            .values(is_published=True)
        )
        count = result.rowcount
        session.commit()
        logger.info(f"Published {count} summaries for {today_start.date()}")
    except Exception as e:
        logger.error(f"Publish job failed: {e}")
        session.rollback()
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    run()
