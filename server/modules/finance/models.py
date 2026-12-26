from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.core.base_model import Base, DocStatus, PostedDocumentMixin, TenantMixin


class Account(TenantMixin, Base):
    __tablename__ = "accounts"

    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False)  # ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE


class Journal(PostedDocumentMixin, Base):
    __tablename__ = "journals"

    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    memo: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    source_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reversal_of_id: Mapped[UUID | None] = mapped_column(ForeignKey("journals.id"), nullable=True)
    status: Mapped[DocStatus] = mapped_column(
        Enum(DocStatus, name="doc_status_enum"), default=DocStatus.DRAFT, nullable=False
    )

    lines: Mapped[list["JournalLine"]] = relationship(
        back_populates="journal", cascade="all, delete-orphan"
    )


class JournalLine(Base):
    __tablename__ = "journal_lines"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    journal_id: Mapped[UUID] = mapped_column(ForeignKey("journals.id"), index=True, nullable=False)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("accounts.id"), index=True, nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"), nullable=False)
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"), nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    journal: Mapped[Journal] = relationship(back_populates="lines")
