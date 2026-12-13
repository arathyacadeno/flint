"""course videos

Revision ID: d1a7c3e5f902
Revises: c9e4f2a8b1d3
Create Date: 2026-12-13
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d1a7c3e5f902"
down_revision: Union[str, Sequence[str], None] = "c9e4f2a8b1d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if "course_videos" in sa.inspect(bind).get_table_names():
        return
    op.create_table(
        "course_videos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("subject", sa.String(100), nullable=False),
        sa.Column("topic", sa.String(100), nullable=True),
        sa.Column("course", sa.String(100), nullable=False),
        sa.Column("curriculum", sa.String(150), nullable=True),
        sa.Column("academic_year", sa.String(20), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("added_by", sa.Integer(), sa.ForeignKey("students.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_course_videos_id", "course_videos", ["id"])
    op.create_index("ix_course_videos_subject", "course_videos", ["subject"])
    op.create_index("ix_course_videos_topic", "course_videos", ["topic"])
    op.create_index("ix_course_videos_course", "course_videos", ["course"])


def downgrade() -> None:
    op.drop_table("course_videos")
