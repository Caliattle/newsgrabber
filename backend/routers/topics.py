from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_current_user
from backend.database import get_db
from backend.models.models import Topic, User, UserTopic

router = APIRouter(tags=["topics"])


class TopicResponse(BaseModel):
    id: int
    name: str


class UserTopicsRequest(BaseModel):
    topic_ids: List[int]


@router.get("/topics", response_model=List[TopicResponse])
async def list_topics(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Topic).order_by(Topic.id))
    topics = result.scalars().all()
    return [TopicResponse(id=t.id, name=t.name) for t in topics]


@router.get("/user/topics", response_model=List[TopicResponse])
async def get_user_topics(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Topic)
        .join(UserTopic, Topic.id == UserTopic.topic_id)
        .where(UserTopic.user_id == user.id)
        .order_by(Topic.id)
    )
    topics = result.scalars().all()
    return [TopicResponse(id=t.id, name=t.name) for t in topics]


@router.post("/user/topics")
async def save_user_topics(
    body: UserTopicsRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Delete existing preferences
    await db.execute(delete(UserTopic).where(UserTopic.user_id == user.id))
    # Insert new preferences
    for tid in body.topic_ids:
        db.add(UserTopic(user_id=user.id, topic_id=tid))
    await db.commit()
    return {"message": "Topics saved", "topic_ids": body.topic_ids}
