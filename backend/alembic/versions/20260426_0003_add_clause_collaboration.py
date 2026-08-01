"""add clause collaboration tables

Revision ID: 20260426_0003
Revises: 20260426_0002
Create Date: 2026-04-26 02:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260426_0003"
down_revision = "20260426_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "clause_comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_id", sa.Integer(), sa.ForeignKey("clauses.id", ondelete="SET NULL"), nullable=True),
        sa.Column("clause_index", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("other_party_access_id", sa.Integer(), sa.ForeignKey("other_party_access.id", ondelete="SET NULL"), nullable=True),
        sa.Column("author_type", sa.String(length=50), nullable=False),
        sa.Column("author_name", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_internal", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_clause_comments_id", "clause_comments", ["id"])

    op.create_table(
        "clause_decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_id", sa.Integer(), sa.ForeignKey("clauses.id", ondelete="SET NULL"), nullable=True),
        sa.Column("clause_index", sa.Integer(), nullable=False),
        sa.Column("negotiation_round_id", sa.Integer(), sa.ForeignKey("negotiation_rounds.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decision", sa.String(length=50), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_clause_decisions_id", "clause_decisions", ["id"])


def downgrade() -> None:
    op.drop_index("ix_clause_decisions_id", table_name="clause_decisions")
    op.drop_table("clause_decisions")
    op.drop_index("ix_clause_comments_id", table_name="clause_comments")
    op.drop_table("clause_comments")
