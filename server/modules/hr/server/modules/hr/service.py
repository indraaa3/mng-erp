from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.base_model import DocStatus
from server.core.exceptions import DomainError
from server.modules.finance.service import JournalLineInput, post_journal
from server.modules.foundation.service import next_doc_number, write_audit_log
from server.modules.hr.models import Employee, PayrollRun


@dataclass(frozen=True)
class PayrollAccountMap:
    salary_expense_account_id: UUID
    bpjs_expense_account_id: UUID
    bpjs_payable_account_id: UUID
    pph21_payable_account_id: UUID
    salary_payable_account_id: UUID


def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def post_payroll_run(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    period_month: str,
    posting_date: date,
    accounts: PayrollAccountMap,
    bpjs_employer_rate: Decimal = Decimal("0.04"),
    bpjs_employee_rate: Decimal = Decimal("0.01"),
    pph21_effective_rate: Decimal = Decimal("0.05"),
) -> PayrollRun:
    employees = db.scalars(
        select(Employee).where(Employee.company_id == company_id, Employee.is_active.is_(True))
    ).all()
    if not employees:
        raise DomainError("Tidak ada karyawan aktif untuk periode penggajian ini.")

    gross = _q(sum((e.base_salary for e in employees), Decimal("0")))
    bpjs_er = _q(gross * bpjs_employer_rate)
    bpjs_ee = _q(gross * bpjs_employee_rate)
    pph21 = _q(gross * pph21_effective_rate)
    net_pay = _q(gross - bpjs_ee - pph21)

    doc_number = next_doc_number(db, company_id=company_id, doc_type="PAY", default_prefix="PAY")
    journal = post_journal(
        db=db,
        company_id=company_id,
        actor_id=actor_id,
        posting_date=posting_date,
        memo=f"Payroll {period_month}",
        source_type="payroll_run",
        source_id=doc_number,
        lines=[
            JournalLineInput(account_id=accounts.salary_expense_account_id, debit=gross, description="Beban gaji"),
            JournalLineInput(account_id=accounts.bpjs_expense_account_id, debit=bpjs_er, description="BPJS pemberi kerja"),
            JournalLineInput(
                account_id=accounts.bpjs_payable_account_id,
                credit=_q(bpjs_er + bpjs_ee),
                description="Hutang BPJS",
            ),
            JournalLineInput(account_id=accounts.pph21_payable_account_id, credit=pph21, description="Hutang PPh 21"),
            JournalLineInput(account_id=accounts.salary_payable_account_id, credit=net_pay, description="Hutang gaji bersih"),
        ],
    )

    run = PayrollRun(
        company_id=company_id,
        doc_number=doc_number,
        status=DocStatus.POSTED,
        period_month=period_month,
        total_gross=gross,
        total_bpjs_employer=bpjs_er,
        total_bpjs_employee=bpjs_ee,
        total_pph21=pph21,
        total_net=net_pay,
        journal_id=journal.id,
        posted_at=datetime.now(timezone.utc),
        posted_by=actor_id,
        created_by=actor_id,
    )
    db.add(run)
    db.flush()
    write_audit_log(
        db,
        company_id=company_id,
        actor_id=actor_id,
        action="PAYROLL_POSTED",
        entity_type="payroll_run",
        entity_id=str(run.id),
        payload={"period_month": period_month, "journal_number": journal.doc_number},
    )
    return run
