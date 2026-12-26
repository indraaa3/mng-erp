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

