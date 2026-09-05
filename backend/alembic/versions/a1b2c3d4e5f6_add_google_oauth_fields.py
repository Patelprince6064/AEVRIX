"""Add Google OAuth fields to users table.

Revision ID: a1b2c3d4e5f6
Revises: 5d0e68d1fcf5
Create Date: 2026-09-05 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "5d0e68d1fcf5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Make hashed_password nullable for Google-only users
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(255),
            nullable=True,
        )

    # Add Google OAuth columns
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("provider", sa.String(20), nullable=False, server_default="email"))
        batch_op.add_column(sa.Column("google_id", sa.String(255), nullable=True, unique=False))
        batch_op.add_column(sa.Column("avatar_url", sa.String(500), nullable=True))
        batch_op.create_index("ix_users_google_id", ["google_id"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index("ix_users_google_id")
        batch_op.drop_column("avatar_url")
        batch_op.drop_column("google_id")
        batch_op.drop_column("provider")

    # Restore hashed_password as non-nullable
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(255),
            nullable=False,
        )
