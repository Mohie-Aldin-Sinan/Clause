"""initial schema

Revision ID: 20260425_0001
Revises:
Create Date: 2026-04-25 20:30:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "20260425_0001"
down_revision = None
branch_labels = None
depends_on = None


plan_type_enum = sa.Enum("free", "founder", "growth", name="plantype")
contract_status_enum = sa.Enum("processing", "completed", "error", name="contractstatus")


def upgrade() -> None:
    bind = op.get_bind()
    plan_type_enum.create(bind, checkfirst=True)
    contract_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("company_name", sa.String(length=255), nullable=True),
        sa.Column("plan", plan_type_enum, nullable=False, server_default="free"),
        sa.Column("stripe_customer_id", sa.String(length=255), nullable=True),
        sa.Column("stripe_subscription_id", sa.String(length=255), nullable=True),
        sa.Column("contracts_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("stripe_customer_id"),
        sa.UniqueConstraint("stripe_subscription_id"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "community_benchmarks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("clause_type", sa.String(length=100), nullable=False),
        sa.Column("average_risk_score", sa.Float(), nullable=True),
        sa.Column("common_language", sa.String(), nullable=True),
        sa.Column("benchmark_text", sa.String(), nullable=True),
        sa.UniqueConstraint("clause_type"),
    )
    op.create_index("ix_community_benchmarks_id", "community_benchmarks", ["id"])
    op.create_index("ix_community_benchmarks_clause_type", "community_benchmarks", ["clause_type"], unique=True)

    op.create_table(
        "contracts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", contract_status_enum, nullable=True, server_default="processing"),
        sa.Column("overall_risk_score", sa.Float(), nullable=True),
        sa.Column("file_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_contracts_id", "contracts", ["id"])

    op.create_table(
        "contract_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("file_key", sa.String(length=255), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_contract_versions_id", "contract_versions", ["id"])

    op.create_table(
        "date_alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("alert_name", sa.String(length=255), nullable=False),
        sa.Column("alert_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_date_alerts_id", "date_alerts", ["id"])

    op.create_table(
        "negotiation_rounds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("ai_diff", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_negotiation_rounds_id", "negotiation_rounds", ["id"])

    op.create_table(
        "other_party_access",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("access_token", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("can_edit", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.UniqueConstraint("access_token"),
    )
    op.create_index("ix_other_party_access_id", "other_party_access", ["id"])
    op.create_index("ix_other_party_access_access_token", "other_party_access", ["access_token"], unique=True)

    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_id", sa.Integer(), sa.ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("full_analysis", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("calculated_risk_score", sa.Float(), nullable=True),
        sa.Column("playbook_violations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_reports_id", "reports", ["id"])

    op.create_table(
        "negotiation_outcomes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("clause_type", sa.String(length=100), nullable=False),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("final_text", sa.Text(), nullable=False),
        sa.Column("was_accepted", sa.Boolean(), nullable=False),
        sa.Column("risk_score_diff", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_negotiation_outcomes_id", "negotiation_outcomes", ["id"])

    op.create_table(
        "playbook_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_type", sa.String(length=100), nullable=False),
        sa.Column("condition", sa.String(length=255), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=True),
        sa.Column("action", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_playbook_rules_id", "playbook_rules", ["id"])

    op.create_table(
        "learned_suggestions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_type", sa.String(length=100), nullable=False),
        sa.Column("rejection_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("suggested_rule", sa.String(length=255), nullable=True),
        sa.Column("is_accepted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index("ix_learned_suggestions_id", "learned_suggestions", ["id"])

    op.create_table(
        "clauses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contract_version_id", sa.Integer(), sa.ForeignKey("contract_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("clause_index", sa.Integer(), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("clause_type", sa.String(length=100), nullable=True),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("worst_case_scenario", sa.Text(), nullable=True),
        sa.Column("suggested_language", sa.Text(), nullable=True),
        sa.Column("is_hallucinated", sa.Integer(), nullable=True, server_default="0"),
    )
    op.create_index("ix_clauses_id", "clauses", ["id"])
    op.create_index("ix_clauses_clause_type", "clauses", ["clause_type"])

    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_id", sa.Integer(), sa.ForeignKey("clauses.id", ondelete="CASCADE"), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
    )
    op.create_index("ix_feedback_id", "feedback", ["id"])


def downgrade() -> None:
    op.drop_index("ix_feedback_id", table_name="feedback")
    op.drop_table("feedback")

    op.drop_index("ix_clauses_clause_type", table_name="clauses")
    op.drop_index("ix_clauses_id", table_name="clauses")
    op.drop_table("clauses")

    op.drop_index("ix_contract_versions_id", table_name="contract_versions")
    op.drop_table("contract_versions")

    op.drop_index("ix_learned_suggestions_id", table_name="learned_suggestions")
    op.drop_table("learned_suggestions")

    op.drop_index("ix_playbook_rules_id", table_name="playbook_rules")
    op.drop_table("playbook_rules")

    op.drop_index("ix_negotiation_outcomes_id", table_name="negotiation_outcomes")
    op.drop_table("negotiation_outcomes")

    op.drop_index("ix_reports_id", table_name="reports")
    op.drop_table("reports")

    op.drop_index("ix_other_party_access_access_token", table_name="other_party_access")
    op.drop_index("ix_other_party_access_id", table_name="other_party_access")
    op.drop_table("other_party_access")

    op.drop_index("ix_negotiation_rounds_id", table_name="negotiation_rounds")
    op.drop_table("negotiation_rounds")

    op.drop_index("ix_date_alerts_id", table_name="date_alerts")
    op.drop_table("date_alerts")

    op.drop_index("ix_contracts_id", table_name="contracts")
    op.drop_table("contracts")

    op.drop_index("ix_community_benchmarks_clause_type", table_name="community_benchmarks")
    op.drop_index("ix_community_benchmarks_id", table_name="community_benchmarks")
    op.drop_table("community_benchmarks")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    contract_status_enum.drop(bind, checkfirst=True)
    plan_type_enum.drop(bind, checkfirst=True)
