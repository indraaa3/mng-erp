import csv
import io
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from server.core.exceptions import DomainError
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from server.core.base_model import DocStatus
from server.modules.foundation.service import next_doc_number, write_audit_log
from server.modules.tax_id.models import TaxInvoice, TaxRateConfig


def get_effective_tax_rate(
    db: Session,
    company_id: UUID,
    tax_code: str,
    on_date: date,
) -> Decimal:
    cfg = db.scalar(
        select(TaxRateConfig)
        .where(
            TaxRateConfig.company_id == company_id,
            TaxRateConfig.tax_code == tax_code,
            TaxRateConfig.effective_from <= on_date,
            or_(TaxRateConfig.effective_to.is_(None), TaxRateConfig.effective_to >= on_date),
        )
        .order_by(TaxRateConfig.effective_from.desc())
    )
    if cfg is None:
        raise DomainError(f"Tarif pajak {tax_code} belum dikonfigurasi untuk tanggal {on_date}.")
    return cfg.rate


def create_tax_invoice(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    direction: str,
    npwp_partner: str,
    tax_code: str,
    tax_date: date,
    dpp_amount: Decimal,
    tax_invoice_no: str | None = None,
) -> TaxInvoice:
    rate = get_effective_tax_rate(db, company_id=company_id, tax_code=tax_code, on_date=tax_date)
    tax_amount = (dpp_amount * rate).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    doc_number = next_doc_number(db, company_id=company_id, doc_type="TAX", default_prefix="TAX")

    inv = TaxInvoice(
        company_id=company_id,
        doc_number=doc_number,
        status=DocStatus.POSTED,
        direction=direction,
        npwp_partner=npwp_partner,
        tax_invoice_no=tax_invoice_no,
        tax_date=tax_date,
        dpp_amount=dpp_amount,
        tax_amount=tax_amount,
        created_by=actor_id,
    )
    db.add(inv)
    db.flush()
    write_audit_log(
        db,
        company_id=company_id,
        actor_id=actor_id,
        action="TAX_INVOICE_CREATED",
        entity_type="tax_invoice",
        entity_id=str(inv.id),
        payload={"tax_code": tax_code, "rate": str(rate), "tax_amount": str(tax_amount)},
    )
    return inv


def export_coretax_csv(
    db: Session,
    company_id: UUID,
    direction: str,
    start_date: date,
    end_date: date,
) -> str:
    rows = db.scalars(
        select(TaxInvoice)
        .where(
            and_(
                TaxInvoice.company_id == company_id,
                TaxInvoice.direction == direction,
                TaxInvoice.status == DocStatus.POSTED,
                TaxInvoice.tax_date >= start_date,
                TaxInvoice.tax_date <= end_date,
            )
        )
        .order_by(TaxInvoice.tax_date.asc())
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Direction", "NPWP_Partner", "Tax_Invoice_No", "Tax_Date", "DPP", "Tax_Amount"]
    )
    for r in rows:
        writer.writerow(
            [
                r.direction,
                r.npwp_partner,
                r.tax_invoice_no or "",
                r.tax_date.isoformat(),
                f"{r.dpp_amount:.2f}",
                f"{r.tax_amount:.2f}",
            ]
        )
        r.coretax_exported = True
    return buf.getvalue()
