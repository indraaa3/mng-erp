from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, Enum, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from server.core.base_model import Base, DocStatus, PostedDocumentMixin, TenantMixin


class Employee(TenantMixin, Base):
    __tablename__ = "employees"

    nik: Mapped[str] = mapped_column(String(32), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    base_salary: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    ptkp_code: Mapped[str] = mapped_column(String(16), default="TK/0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PayrollRun(PostedDocumentMixin, Base):
    __tablename__ = "payroll_runs"

    period_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    total_gross: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    total_bpjs_employer: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    total_bpjs_employee: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    total_pph21: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    total_net: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    journal_id: Mapped[UUID | None] = mapped_column(nullable=True)
    status: Mapped[DocStatus] = mapped_column(
        Enum(DocStatus, name="doc_status_enum"), default=DocStatus.DRAFT, nullable=False
    )
