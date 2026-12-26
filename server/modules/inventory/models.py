from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from server.core.base_model import Base, TenantMixin


class Warehouse(TenantMixin, Base):
    __tablename__ = "warehouses"

    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)


class StockMove(TenantMixin, Base):
    __tablename__ = "stock_moves"

    product_id: Mapped[UUID] = mapped_column(index=True, nullable=False)
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id"), index=True, nullable=False
    )
    qty_delta: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal(0), nullable=False)
    ref_type: Mapped[str] = mapped_column(String(64), nullable=False)
    ref_id: Mapped[str] = mapped_column(String(64), nullable=False)


class StockBalance(TenantMixin, Base):
    __tablename__ = "stock_balances"
    __table_args__ = (
        UniqueConstraint("company_id", "warehouse_id", "product_id", name="uq_bal_wh_prod"),
    )

    product_id: Mapped[UUID] = mapped_column(index=True, nullable=False)
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id"), index=True, nullable=False
    )
    qty_on_hand: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal(0), nullable=False)
