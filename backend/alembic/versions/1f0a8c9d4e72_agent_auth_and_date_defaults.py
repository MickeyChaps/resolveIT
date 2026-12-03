"""Add agent authentication and safe timestamp defaults.

Revision ID: 1f0a8c9d4e72
Revises: 0d33c760bf71
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "1f0a8c9d4e72"
down_revision: str | Sequence[str] | None = "0d33c760bf71"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("password", sa.String(length=255), nullable=False, server_default=""),
        schema="public",
    )
    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Boolean(),
        server_default=sa.true(),
        schema="public",
    )
    op.alter_column(
        "agents",
        "password",
        existing_type=sa.String(length=255),
        server_default=None,
        schema="public",
    )
    op.add_column(
        "agents",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        schema="public",
    )

    for table in ("departments", "agents", "users", "tickets", "comments"):
        op.alter_column(
            table,
            "date_updated",
            existing_type=sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            schema="public",
        )

    op.alter_column(
        "comments",
        "user_comments_id",
        existing_type=sa.Integer(),
        nullable=True,
        schema="public",
    )
    op.alter_column(
        "comments",
        "agent_comments_id",
        existing_type=sa.Integer(),
        nullable=True,
        schema="public",
    )


def downgrade() -> None:
    op.alter_column(
        "comments",
        "agent_comments_id",
        existing_type=sa.Integer(),
        nullable=False,
        schema="public",
    )
    op.alter_column(
        "comments",
        "user_comments_id",
        existing_type=sa.Integer(),
        nullable=False,
        schema="public",
    )
    for table in ("departments", "agents", "users", "tickets", "comments"):
        op.alter_column(
            table,
            "date_updated",
            existing_type=sa.DateTime(timezone=True),
            server_default=None,
            schema="public",
        )
    op.drop_column("agents", "is_active", schema="public")
    op.drop_column("agents", "password", schema="public")
    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Boolean(),
        server_default=None,
        schema="public",
    )
