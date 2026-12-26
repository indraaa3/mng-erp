from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from server.core.config import settings
from server.core.database import get_db
from server.core.exceptions import DomainError
from server.core.posting import atomic_tx
from server.modules.finance.service import JournalLineInput, post_journal, reverse_journal

app = FastAPI(title=settings.app_name, version="0.1.0")


class JournalLineDTO(BaseModel):
    account_id: UUID
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    description: str = ""


class PostJournalRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    posting_date: date
    memo: str = ""
    lines: list[JournalLineDTO]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.post("/api/v1/finance/journals")
def api_post_journal(req: PostJournalRequest, db: Session = Depends(get_db)) -> dict:
    try:
        with atomic_tx(db):
            journal = post_journal(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                posting_date=req.posting_date,
                memo=req.memo,
                lines=[JournalLineInput(**l.model_dump()) for l in req.lines],
            )
            return {"id": str(journal.id), "doc_number": journal.doc_number, "status": journal.status}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/finance/journals/{journal_id}/reverse")
def api_reverse_journal(
    journal_id: UUID,
    company_id: UUID,
    actor_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> dict:
    try:
        with atomic_tx(db):
            rev = reverse_journal(db=db, company_id=company_id, actor_id=actor_id, journal_id=journal_id)
            return {"id": str(rev.id), "doc_number": rev.doc_number, "status": rev.status}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from server.modules.fixed_assets.service import DepreciationAccountMap, run_monthly_depreciation
from server.modules.hr.service import PayrollAccountMap, post_payroll_run
from server.modules.tax_id.service import create_tax_invoice, export_coretax_csv


class TaxInvoiceRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    direction: str
    npwp_partner: str
    tax_code: str
    tax_date: date
    dpp_amount: Decimal
    tax_invoice_no: str | None = None


class PayrollRunRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    period_month: str
    posting_date: date
    salary_expense_account_id: UUID
    bpjs_expense_account_id: UUID
    bpjs_payable_account_id: UUID
    pph21_payable_account_id: UUID
    salary_payable_account_id: UUID


class DepreciationRunRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    period_month: str
    posting_date: date
    depreciation_expense_account_id: UUID
    accum_depreciation_account_id: UUID


@app.post("/api/v1/tax/invoices")
def api_create_tax_invoice(req: TaxInvoiceRequest, db: Session = Depends(get_db)) -> dict:
    try:
        with atomic_tx(db):
            inv = create_tax_invoice(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                direction=req.direction,
                npwp_partner=req.npwp_partner,
                tax_code=req.tax_code,
                tax_date=req.tax_date,
                dpp_amount=req.dpp_amount,
                tax_invoice_no=req.tax_invoice_no,
            )
            return {"id": str(inv.id), "doc_number": inv.doc_number, "tax_amount": str(inv.tax_amount)}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.get("/api/v1/tax/coretax/export", response_class=PlainTextResponse)
def api_export_coretax(
    company_id: UUID,
    direction: str,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
) -> str:
    with atomic_tx(db):
        return export_coretax_csv(db=db, company_id=company_id, direction=direction, start_date=start_date, end_date=end_date)


@app.post("/api/v1/hr/payrolls/post")
def api_post_payroll(req: PayrollRunRequest, db: Session = Depends(get_db)) -> dict:
    try:
        with atomic_tx(db):
            run = post_payroll_run(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                period_month=req.period_month,
                posting_date=req.posting_date,
                accounts=PayrollAccountMap(
                    salary_expense_account_id=req.salary_expense_account_id,
                    bpjs_expense_account_id=req.bpjs_expense_account_id,
                    bpjs_payable_account_id=req.bpjs_payable_account_id,
                    pph21_payable_account_id=req.pph21_payable_account_id,
                    salary_payable_account_id=req.salary_payable_account_id,
                ),
            )
            return {"id": str(run.id), "doc_number": run.doc_number, "total_net": str(run.total_net)}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/fixed-assets/depreciation/run")
def api_run_depreciation(req: DepreciationRunRequest, db: Session = Depends(get_db)) -> dict:
    try:
        with atomic_tx(db):
            items = run_monthly_depreciation(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                period_month=req.period_month,
                posting_date=req.posting_date,
                accounts=DepreciationAccountMap(
                    depreciation_expense_account_id=req.depreciation_expense_account_id,
                    accum_depreciation_account_id=req.accum_depreciation_account_id,
                ),
            )
            return {"posted_count": len(items), "items": items}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


