"""Initial schema with users, topics, articles, summaries

Revision ID: 001
Revises:
Create Date: 2026-04-19

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(150), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )

    # Topics table
    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    # User-topic preferences
    op.create_table(
        "user_topics",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "topic_id"),
    )

    # Articles table
    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("raw_content", sa.Text(), nullable=True),
        sa.Column("source_name", sa.String(200), nullable=False),
        sa.Column("scraped_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("published_date", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_articles_url_day",
        "articles",
        ["url", sa.text("DATE(scraped_at)")],
        unique=True,
    )

    # Summaries table
    op.create_table(
        "summaries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("top_source_url", sa.Text(), nullable=True),
        sa.Column("is_published", sa.Boolean(), default=False, nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("article_id"),
    )

    # Seed the 5 topics
    op.execute("INSERT INTO topics (name) VALUES ('Tech'), ('Politics'), ('Business'), ('Sports'), ('Science')")

    # Seed a default admin user. Password: 'admin' (bcrypt, cost 12).
    # Change this hash (or the password after login) before any non-local use.
    op.execute(
        "INSERT INTO users (username, hashed_password) VALUES "
        "('admin', '$2b$12$E1Yvzqm2mATH4THU49Q3UOiM9kwCAkRl0EqZOI9UVfVqrdFbIuGN6')"
    )


def downgrade() -> None:
    op.drop_table("summaries")
    op.drop_index("ix_articles_url_day", table_name="articles")
    op.drop_table("articles")
    op.drop_table("user_topics")
    op.drop_table("topics")
    op.drop_table("users")
