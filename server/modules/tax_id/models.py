from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, Date, Enum, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from server.core.base_model import Base, DocStatus, PostedDocumentMixin, TenantMixin


class TaxRateConfig(TenantMixin, Base):
    __tablename__ = "tax_rate_configs"

    tax_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    tax_type: Mapped[str] = mapped_column(String(32), nullable=False)  # PPN, PPH21, PPH23, PPH4_2
    rate: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)


class TaxInvoice(PostedDocumentMixin, Base):
    __tablename__ = "tax_invoices"

    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # OUTPUT, INPUT, WITHHOLDING
    npwp_partner: Mapped[str] = mapped_column(String(32), nullable=False)
    tax_invoice_no: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tax_date: Mapped[date] = mapped_column(Date, nullable=False)
    dpp_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    coretax_exported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[DocStatus] = mapped_column(
        Enum(DocStatus, name="doc_status_enum"), default=DocStatus.DRAFT, nullable=False
    )
