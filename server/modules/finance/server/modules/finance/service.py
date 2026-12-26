from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from server.core.base_model import DocStatus
from server.core.exceptions import DomainError
from server.modules.finance.models import Journal, JournalLine
from server.modules.foundation.service import next_doc_number, write_audit_log


@dataclass(frozen=True)
class JournalLineInput:
    account_id: UUID
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    description: str = ""


def post_journal(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    posting_date: date,
    lines: list[JournalLineInput],
    memo: str = "",
    source_type: str | None = None,
    source_id: str | None = None,
    reversal_of_id: UUID | None = None,
) -> Journal:
    if len(lines) < 2:
        raise DomainError("Jurnal minimal memiliki 2 baris.")

    total_debit = Decimal("0")
    total_credit = Decimal("0")
    for line in lines:
        if line.debit < 0 or line.credit < 0:
            raise DomainError("Debit dan kredit tidak boleh negatif.")
        if (line.debit > 0 and line.credit > 0) or (line.debit == 0 and line.credit == 0):
            raise DomainError("Setiap baris jurnal harus memiliki debit atau kredit saja.")
        total_debit += line.debit
        total_credit += line.credit

    if total_debit != total_credit or total_debit <= 0:
        raise DomainError("Jurnal tidak seimbang (total debit harus sama dengan kredit).")

    doc_number = next_doc_number(db, company_id=company_id, doc_type="JRN", default_prefix="JRN")
    journal = Journal(
        company_id=company_id,
        doc_number=doc_number,
        posting_date=posting_date,
        memo=memo,
        source_type=source_type,
        source_id=source_id,
        reversal_of_id=reversal_of_id,
        status=DocStatus.POSTED,
        posted_at=datetime.now(timezone.utc),
        posted_by=actor_id,
        created_by=actor_id,
        lines=[
            JournalLine(
                account_id=l.account_id,
                debit=l.debit,
                credit=l.credit,
                description=l.description,
            )
            for l in lines
        ],
    )
    db.add(journal)
    db.flush()

    write_audit_log(
        db,
        company_id=company_id,
        actor_id=actor_id,
        action="JOURNAL_POSTED",
        entity_type="journal",
        entity_id=str(journal.id),
        payload={"doc_number": doc_number, "total": str(total_debit)},
    )
    return journal


def reverse_journal(db: Session, company_id: UUID, actor_id: UUID | None, journal_id: UUID) -> Journal:
    original = db.scalar(
        select(Journal)
        .options(selectinload(Journal.lines))
        .where(Journal.id == journal_id, Journal.company_id == company_id)
    )
    if original is None:
        raise DomainError("Jurnal tidak ditemukan.", status_code=404)
    if original.status != DocStatus.POSTED:
        raise DomainError("Hanya jurnal POSTED yang dapat dibalik.")
    if original.reversed_by_id is not None:
        raise DomainError("Jurnal sudah pernah dibalik.")

    reversed_lines = [
        JournalLineInput(
            account_id=line.account_id,
            debit=line.credit,
            credit=line.debit,
            description=f"Reversal {original.doc_number}: {line.description}".strip(),
        )
        for line in original.lines
    ]
    reversal = post_journal(
        db=db,
        company_id=company_id,
        actor_id=actor_id,
        posting_date=date.today(),
        lines=reversed_lines,
        memo=f"Reversal of {original.doc_number}",
        source_type="journal_reversal",
        source_id=str(original.id),
        reversal_of_id=original.id,
    )
    original.reversed_by_id = reversal.id
    return reversal
