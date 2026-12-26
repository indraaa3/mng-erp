from collections.abc import Sequence
from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_add_tax_hr_assets"
down_revision: Union[str, None] = "0001_init_mng_erp"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("tax_rate_configs"):
        op.create_table(
            "tax_rate_configs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("tax_code", sa.String(length=32), nullable=False),
            sa.Column("rate", sa.Numeric(10, 4), nullable=False),
            sa.Column("effective_from", sa.Date(), nullable=False),
            sa.Column("effective_to", sa.Date(), nullable=True),
        )

    if not inspector.has_table("tax_invoices"):
        op.create_table(
            "tax_invoices",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("doc_number", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("direction", sa.String(length=16), nullable=False),
            sa.Column("npwp_partner", sa.String(length=32), nullable=False),
            sa.Column("tax_invoice_no", sa.String(length=64), nullable=True),
            sa.Column("tax_date", sa.Date(), nullable=False),
            sa.Column("dpp_amount", sa.Numeric(18, 4), nullable=False),
            sa.Column("tax_amount", sa.Numeric(18, 4), nullable=False),
            sa.Column(
                "coretax_exported",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
            sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )

    if not inspector.has_table("employees"):
        op.create_table(
            "employees",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("base_salary", sa.Numeric(18, 4), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        )

    if not inspector.has_table("payroll_runs"):
        op.create_table(
            "payroll_runs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("doc_number", sa.String(length=64), nullable=False),
            sa.Column("period_month", sa.String(length=16), nullable=False),
            sa.Column("total_net", sa.Numeric(18, 4), nullable=False),
            sa.Column("journal_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("posted_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        )

    if not inspector.has_table("fixed_assets"):
        op.create_table(
            "fixed_assets",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("code", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("acquisition_date", sa.Date(), nullable=False),
            sa.Column("acquisition_cost", sa.Numeric(18, 4), nullable=False),
            sa.Column("salvage_value", sa.Numeric(18, 4), nullable=False, server_default="0"),
            sa.Column("useful_life_months", sa.Integer(), nullable=False),
            sa.Column("accum_depreciation", sa.Numeric(18, 4), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
        )

    if not inspector.has_table("depreciation_lines"):
        op.create_table(
            "depreciation_lines",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "asset_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("fixed_assets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("period_month", sa.String(length=16), nullable=False),
            sa.Column("amount", sa.Numeric(18, 4), nullable=False),
            sa.Column("journal_id", postgresql.UUID(as_uuid=True), nullable=True),
        )

    if not inspector.has_table("integration_events"):
        op.create_table(
            "integration_events",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "company_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("companies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=128), nullable=False),
            sa.Column(
                "payload",
                postgresql.JSONB(),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )


def downgrade() -> None:
    op.drop_table("integration_events")
    op.drop_table("depreciation_lines")
    op.drop_table("fixed_assets")
    op.drop_table("payroll_runs")
    op.drop_table("employees")
    op.drop_table("tax_invoices")
    op.drop_table("tax_rate_configs")
