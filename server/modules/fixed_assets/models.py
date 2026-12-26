from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from server.core.base_model import Base, TenantMixin


class FixedAsset(TenantMixin, Base):
    __tablename__ = "fixed_assets"

    asset_code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    acquisition_date: Mapped[date] = mapped_column(Date, nullable=False)
    acquisition_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    salvage_value: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal(0), nullable=False
    )
    useful_life_months: Mapped[int] = mapped_column(Integer, nullable=False)
    accum_depreciation: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal(0), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)


class DepreciationLine(TenantMixin, Base):
    __tablename__ = "depreciation_lines"
    __table_args__ = (
        UniqueConstraint("company_id", "asset_id", "period_month", name="uq_depr_asset_period"),
    )

    asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("fixed_assets.id"), index=True, nullable=False
    )
    period_month: Mapped[str] = mapped_column(String(7), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    journal_id: Mapped[UUID | None] = mapped_column(nullable=True)
