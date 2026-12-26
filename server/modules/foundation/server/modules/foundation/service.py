from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.exceptions import UnauthorizedError
from server.core.security import create_access_token, verify_password, verify_totp
from server.modules.foundation.models import AuditLog, Sequence, User


def next_doc_number(db: Session, company_id: UUID, doc_type: str, default_prefix: str) -> str:
    stmt = (
        select(Sequence)
        .where(Sequence.company_id == company_id, Sequence.doc_type == doc_type)
        .with_for_update()
    )
    seq = db.scalar(stmt)
    if seq is None:
        seq = Sequence(
            company_id=company_id,
            doc_type=doc_type,
            prefix=default_prefix,
            next_number=1,
            padding=6,
        )
        db.add(seq)
        db.flush()

    number = f"{seq.prefix}-{seq.next_number:0{seq.padding}d}"
    seq.next_number += 1
    return number


def write_audit_log(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            company_id=company_id,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload or {},
        )
    )


def authenticate_user(
    db: Session,
    company_id: UUID,
    email: str,
    password: str,
    totp_code: str | None = None,
) -> str:
    user = db.scalar(
        select(User).where(
            User.company_id == company_id,
            User.email == email.lower().strip(),
            User.is_active.is_(True),
        )
    )
    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Email atau password salah")

    if user.totp_enabled:
        if not totp_code or not user.totp_secret or not verify_totp(user.totp_secret, totp_code):
            raise UnauthorizedError("Kode 2FA tidak valid")

    return create_access_token(user_id=user.id, company_id=user.company_id, permissions=["*"])
