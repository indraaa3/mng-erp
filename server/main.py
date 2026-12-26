from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from server.core.database import get_db
from server.core.exceptions import DomainError
from server.modules.finance.service import JournalLineInput, post_journal, reverse_journal
from server.modules.hr.service import PayrollAccountMap, post_payroll_run
from server.modules.pos.service import sync_offline_pos_order
from server.modules.purchasing.service import GoodsReceiptAccountMap, post_goods_receipt
from server.modules.sales.service import SalesInvoiceAccountMap
from sqlalchemy.orm import Session

from server.core.config import settings
from server.core.posting import atomic_tx
from server.modules.fixed_assets.service import DepreciationAccountMap, run_monthly_depreciation
from server.modules.tax_id.service import create_tax_invoice, export_coretax_csv

DbSession = Annotated[Session, Depends(get_db)]

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
INDEX_FILE = STATIC_DIR / "index.html"

app = FastAPI(title=settings.app_name, version="0.2.0")


class JournalLineDTO(BaseModel):
    account_id: UUID
    debit: Decimal = Decimal(0)
    credit: Decimal = Decimal(0)
    description: str = ""


class PostJournalRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    posting_date: date
    memo: str = ""
    lines: list[JournalLineDTO]


class GoodsReceiptRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    receipt_id: str
    product_id: UUID
    warehouse_id: UUID
    qty: Decimal
    unit_cost: Decimal
    inventory_account_id: UUID
    grni_account_id: UUID
    posting_date: date


class PosSyncOrderDTO(BaseModel):
    client_order_uuid: str
    product_id: UUID
    warehouse_id: UUID
    qty: Decimal
    unit_price: Decimal
    unit_cost: Decimal
    vat_rate: Decimal = Decimal(0)
    posting_date: date


class PosSyncRequest(BaseModel):
    company_id: UUID
    actor_id: UUID | None = None
    ar_account_id: UUID
    revenue_account_id: UUID
    tax_payable_account_id: UUID
    cogs_account_id: UUID
    inventory_account_id: UUID
    orders: list[PosSyncOrderDTO]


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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


if STATIC_DIR.is_dir():
    existing_paths = {getattr(route, "path", None) for route in app.routes}
    if "/static" not in existing_paths:
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/app", include_in_schema=False)
    def serve_app() -> FileResponse:
        if not INDEX_FILE.is_file():
            raise HTTPException(status_code=404, detail="index.html tidak ditemukan.")
        return FileResponse(path=str(INDEX_FILE), media_type="text/html; charset=utf-8")

    @app.get("/", include_in_schema=False)
    def serve_root():
        if not INDEX_FILE.is_file():
            return JSONResponse(
                status_code=200,
                content={"app": settings.app_name, "health": "/health", "docs": "/docs"},
            )
        return FileResponse(path=str(INDEX_FILE), media_type="text/html; charset=utf-8")


@app.post("/api/v1/finance/journals")
def api_post_journal(req: PostJournalRequest, db: DbSession) -> dict:
    try:
        with atomic_tx(db):
            journal = post_journal(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                posting_date=req.posting_date,
                memo=req.memo,
                lines=[JournalLineInput(**line.model_dump()) for line in req.lines],
            )
            return {
                "id": str(journal.id),
                "doc_number": journal.doc_number,
                "status": journal.status,
            }
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/finance/journals/{journal_id}/reverse")
def api_reverse_journal(
    journal_id: UUID,
    company_id: UUID,
    db: DbSession,
    actor_id: UUID | None = None,
) -> dict:
    try:
        with atomic_tx(db):
            rev = reverse_journal(
                db=db,
                company_id=company_id,
                actor_id=actor_id,
                journal_id=journal_id,
            )
            return {"id": str(rev.id), "doc_number": rev.doc_number, "status": rev.status}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/purchasing/goods-receipts")
def api_goods_receipt(req: GoodsReceiptRequest, db: DbSession) -> dict:
    try:
        with atomic_tx(db):
            return post_goods_receipt(
                db=db,
                company_id=req.company_id,
                actor_id=req.actor_id,
                receipt_id=req.receipt_id,
                product_id=req.product_id,
                warehouse_id=req.warehouse_id,
                qty=req.qty,
                unit_cost=req.unit_cost,
                accounts=GoodsReceiptAccountMap(
                    inventory_account_id=req.inventory_account_id,
                    grni_account_id=req.grni_account_id,
                ),
                posting_date=req.posting_date,
            )
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/pos/sync")
def api_pos_sync(req: PosSyncRequest, db: DbSession) -> dict:
    acct_map = SalesInvoiceAccountMap(
        ar_account_id=req.ar_account_id,
        revenue_account_id=req.revenue_account_id,
        tax_payable_account_id=req.tax_payable_account_id,
        cogs_account_id=req.cogs_account_id,
        inventory_account_id=req.inventory_account_id,
    )
    results = []
    try:
        with atomic_tx(db):
            for order in req.orders:
                results.append(
                    sync_offline_pos_order(
                        db=db,
                        company_id=req.company_id,
                        actor_id=req.actor_id,
                        client_order_uuid=order.client_order_uuid,
                        product_id=order.product_id,
                        warehouse_id=order.warehouse_id,
                        qty=order.qty,
                        unit_price=order.unit_price,
                        unit_cost=order.unit_cost,
                        vat_rate=order.vat_rate,
                        accounts=acct_map,
                        posting_date=order.posting_date,
                    )
                )
        return {"synced_count": len(results), "results": results}
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/tax/invoices")
def api_create_tax_invoice(req: TaxInvoiceRequest, db: DbSession) -> dict:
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
            return {
                "id": str(inv.id),
                "doc_number": inv.doc_number,
                "tax_amount": str(inv.tax_amount),
            }
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.get("/api/v1/tax/coretax/export", response_class=PlainTextResponse)
def api_export_coretax(
    company_id: UUID,
    direction: str,
    start_date: date,
    end_date: date,
    db: DbSession,
) -> str:
    with atomic_tx(db):
        return export_coretax_csv(
            db=db,
            company_id=company_id,
            direction=direction,
            start_date=start_date,
            end_date=end_date,
        )


@app.post("/api/v1/hr/payrolls/post")
def api_post_payroll(req: PayrollRunRequest, db: DbSession) -> dict:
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
            return {
                "id": str(run.id),
                "doc_number": run.doc_number,
                "total_net": str(run.total_net),
            }
    except DomainError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/v1/fixed-assets/depreciation/run")
def api_run_depreciation(req: DepreciationRunRequest, db: DbSession) -> dict:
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
