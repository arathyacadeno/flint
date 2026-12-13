"""study group join codes

Revision ID: c9e4f2a8b1d3
Revises: a9c31d7f0e2b
Create Date: 2026-12-05
"""
from typing import Sequence, Union
import secrets

from alembic import op
import sqlalchemy as sa


revision: str = "c9e4f2a8b1d3"
down_revision: Union[str, Sequence[str], None] = "a9c31d7f0e2b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("study_groups")}
    if "join_code" not in columns:
        op.add_column("study_groups", sa.Column("join_code", sa.String(length=16), nullable=True))

    rows = bind.execute(sa.text("SELECT id, join_code FROM study_groups")).fetchall()
    used_codes = {row[1] for row in rows if row[1]}
    for group_id, existing_code in rows:
        if not existing_code:
            code = secrets.token_hex(4).upper()
            while code in used_codes:
                code = secrets.token_hex(4).upper()
            used_codes.add(code)
            bind.execute(
                sa.text("UPDATE study_groups SET join_code = :code WHERE id = :id"),
                {"code": code, "id": group_id},
            )

    indexes = {idx["name"] for idx in inspector.get_indexes("study_groups") if idx.get("name")}
    uniques = {uc["name"] for uc in inspector.get_unique_constraints("study_groups") if uc.get("name")}
    if "uq_study_group_join_code" not in uniques and "uq_study_group_join_code" not in indexes:
        op.create_unique_constraint("uq_study_group_join_code", "study_groups", ["join_code"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    uniques = {uc["name"] for uc in inspector.get_unique_constraints("study_groups") if uc.get("name")}
    if "uq_study_group_join_code" in uniques:
        op.drop_constraint("uq_study_group_join_code", "study_groups", type_="unique")
    columns = {col["name"] for col in inspector.get_columns("study_groups")}
    if "join_code" in columns:
        op.drop_column("study_groups", "join_code")
