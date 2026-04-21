import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from backend.models.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(150), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    topics = relationship("Topic", secondary="user_topics", back_populates="users")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)

    users = relationship("User", secondary="user_topics", back_populates="topics")


class UserTopic(Base):
    __tablename__ = "user_topics"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True)


class Article(Base):
    __tablename__ = "articles"
    __table_args__ = (
        Index(
            "ix_articles_url_day",
            "url",
            func.date("scraped_at"),
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    url = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    raw_content = Column(Text, nullable=True)
    source_name = Column(String(200), nullable=False)
    scraped_at = Column(DateTime, server_default=func.now(), nullable=False)
    published_date = Column(DateTime, nullable=True)

    topic = relationship("Topic")
    summary = relationship("Summary", back_populates="article", uselist=False)


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), unique=True, nullable=False)
    summary_text = Column(Text, nullable=False)
    top_source_url = Column(Text, nullable=True)
    importance_score = Column(Integer, nullable=False, default=5)
    is_published = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    article = relationship("Article", back_populates="summary")
