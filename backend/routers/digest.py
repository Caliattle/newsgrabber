import datetime
from typing import List, Optional

import pytz
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.auth import get_current_user
from backend.config import APP_TIMEZONE
from backend.database import get_db
from backend.models.models import Article, Summary, Topic, User, UserTopic

router = APIRouter(tags=["digest"])

tz = pytz.timezone(APP_TIMEZONE)


class SummaryItem(BaseModel):
    id: int
    summary_text: str
    top_source_url: Optional[str]
    importance_score: int = 5
    topic_id: int
    topic_name: str
    article_title: str
    source_name: str
    created_at: datetime.datetime


class DigestResponse(BaseModel):
    items: List[SummaryItem]
    total_count: int


class ArchiveResponse(BaseModel):
    items: List[SummaryItem]
    total: int


@router.get("/digest", response_model=DigestResponse)
async def get_digest(
    topic_id: int = Query(...),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.datetime.now(tz)
    today_start_local = now.replace(hour=0, minute=0, second=0, microsecond=0)
    # created_at is TIMESTAMP WITHOUT TIME ZONE (naive UTC); match that.
    today_start = today_start_local.astimezone(pytz.UTC).replace(tzinfo=None)

    base_filter = and_(
        Summary.is_published == True,
        Summary.created_at >= today_start,
        Article.topic_id == topic_id,
    )

    # Count total
    count_query = (
        select(func.count(Summary.id))
        .join(Article, Summary.article_id == Article.id)
        .where(base_filter)
    )
    total_result = await db.execute(count_query)
    total_count = total_result.scalar() or 0

    # Fetch items
    query = (
        select(Summary)
        .join(Article, Summary.article_id == Article.id)
        .join(Topic, Article.topic_id == Topic.id)
        .options(joinedload(Summary.article).joinedload(Article.topic))
        .where(base_filter)
        .order_by(Summary.importance_score.desc(), Summary.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    result = await db.execute(query)
    summaries = result.scalars().unique().all()

    items = [
        SummaryItem(
            id=s.id,
            summary_text=s.summary_text,
            top_source_url=s.top_source_url,
            importance_score=s.importance_score,
            topic_id=s.article.topic_id,
            topic_name=s.article.topic.name,
            article_title=s.article.title,
            source_name=s.article.source_name,
            created_at=s.created_at,
        )
        for s in summaries
    ]

    return DigestResponse(items=items, total_count=total_count)


@router.get("/archive", response_model=ArchiveResponse)
async def get_archive(
    topic_id: Optional[int] = Query(None),
    keyword: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    base = (
        select(Summary)
        .join(Article, Summary.article_id == Article.id)
        .join(Topic, Article.topic_id == Topic.id)
        .options(joinedload(Summary.article).joinedload(Article.topic))
        .where(Summary.is_published == True)
    )

    count_base = (
        select(func.count(Summary.id))
        .join(Article, Summary.article_id == Article.id)
        .where(Summary.is_published == True)
    )

    if topic_id is not None:
        base = base.where(Article.topic_id == topic_id)
        count_base = count_base.where(Article.topic_id == topic_id)

    if keyword:
        base = base.where(Summary.summary_text.ilike(f"%{keyword}%"))
        count_base = count_base.where(Summary.summary_text.ilike(f"%{keyword}%"))

    if date_from:
        dt_from_local = tz.localize(datetime.datetime.strptime(date_from, "%Y-%m-%d"))
        dt_from = dt_from_local.astimezone(pytz.UTC).replace(tzinfo=None)
        base = base.where(Summary.created_at >= dt_from)
        count_base = count_base.where(Summary.created_at >= dt_from)

    if date_to:
        dt_to_local = tz.localize(
            datetime.datetime.strptime(date_to, "%Y-%m-%d") + datetime.timedelta(days=1)
        )
        dt_to = dt_to_local.astimezone(pytz.UTC).replace(tzinfo=None)
        base = base.where(Summary.created_at < dt_to)
        count_base = count_base.where(Summary.created_at < dt_to)

    total_result = await db.execute(count_base)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = base.order_by(Summary.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    summaries = result.scalars().unique().all()

    items = [
        SummaryItem(
            id=s.id,
            summary_text=s.summary_text,
            top_source_url=s.top_source_url,
            importance_score=s.importance_score,
            topic_id=s.article.topic_id,
            topic_name=s.article.topic.name,
            article_title=s.article.title,
            source_name=s.article.source_name,
            created_at=s.created_at,
        )
        for s in summaries
    ]

    return ArchiveResponse(items=items, total=total)
