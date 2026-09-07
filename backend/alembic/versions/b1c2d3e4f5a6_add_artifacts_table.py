"""Add artifacts table for Phase 19 Document Generation.

Revision ID: b1c2d3e4f5a6
Revises: a1b2c3d4e5f6
Create Date: 2026-09-07
"""
from alembic import op
import sqlalchemy as sa

revision = "b1c2d3e4f5a6"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "artifacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("format", sa.String(10), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="generating"),
        sa.Column("title", sa.String(500), nullable=False, server_default=""),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("source", sa.String(50), nullable=True, server_default="manual"),
        sa.Column("sources_json", sa.Text, nullable=True, server_default="[]"),
        sa.Column("checksum", sa.String(64), nullable=True),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("sheet_count", sa.Integer, nullable=True),
        sa.Column("slide_count", sa.Integer, nullable=True),
        sa.Column("metadata_json", sa.Text, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_artifact_user", "artifacts", ["user_id"])
    op.create_index("idx_artifact_status", "artifacts", ["status"])
    op.create_index("idx_artifact_format", "artifacts", ["format"])
    op.create_index("idx_artifact_user_status", "artifacts", ["user_id", "status"])


def downgrade() -> None:
    op.drop_index("idx_artifact_user_status", table_name="artifacts")
    op.drop_index("idx_artifact_format", table_name="artifacts")
    op.drop_index("idx_artifact_status", table_name="artifacts")
    op.drop_index("idx_artifact_user", table_name="artifacts")
    op.drop_table("artifacts")
