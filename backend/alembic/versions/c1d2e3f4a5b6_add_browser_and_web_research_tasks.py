"""Add browser_tasks and web_research_tasks tables.

Revision ID: c1d2e3f4a5b6
Revises: b1c2d3e4f5a6
Create Date: 2026-10-09
"""
from alembic import op
import sqlalchemy as sa

revision = "c1d2e3f4a5b6"
down_revision = "b1c2d3e4f5a6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. browser_tasks
    op.create_table(
        "browser_tasks",
        sa.Column("task_id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False, index=True),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, default="pending"),
        sa.Column("start_url", sa.String(2048), nullable=True),
        sa.Column("final_url", sa.String(2048), nullable=True),
        sa.Column("result_summary", sa.Text(), nullable=True),
        sa.Column("extracted_data", sa.JSON(), nullable=True),
        sa.Column("steps", sa.JSON(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("steps_taken", sa.Integer(), default=0),
        sa.Column("requires_approval", sa.Boolean(), default=False),
        sa.Column("approval_payload", sa.JSON(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 2. web_research_tasks
    op.create_table(
        "web_research_tasks",
        sa.Column("task_id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False, index=True),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("mode", sa.String(32), nullable=False, default="single_page"),
        sa.Column("status", sa.String(32), nullable=False, default="pending"),
        sa.Column("start_urls", sa.JSON(), nullable=True),
        sa.Column("allowed_domains", sa.JSON(), nullable=True),
        sa.Column("max_pages", sa.Integer(), default=5),
        sa.Column("max_depth", sa.Integer(), default=1),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("pages", sa.JSON(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.Column("pages_count", sa.Integer(), default=0),
        sa.Column("ingested", sa.Boolean(), default=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("collection_name", sa.String(128), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("web_research_tasks")
    op.drop_table("browser_tasks")
