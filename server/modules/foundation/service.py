from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.exceptions import UnauthorizedError
from server.core.security import create_access_token, verify_password, verify_totp
from server.modules.foundation.models import AuditLog, Sequence, User


def next_doc_number(
    db: Session,
    company_id: UUID,
    doc_type: str,
    default_prefix: str,
) -> str:
    seq = db.scalar(
        select(Sequence).where(
            Sequence.company_id == company_id,
            Sequence.doc_type == doc_type,
        )
    )
    if seq is None:
        seq = Sequence(
            company_id=company_id,
            doc_type=doc_type,
            prefix=default_prefix,
            last_number=0,
        )
        db.add(seq)
        db.flush()

    seq.last_number += 1
    db.flush()
    return f"{seq.prefix}-{seq.last_number:06d}"


def write_audit_log(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    log = AuditLog(
        company_id=company_id,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload or {},
    )
    db.add(log)
    db.flush()
    return log


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    totp_code: str | None = None,
) -> str:
    user = db.scalar(select(User).where(User.email == email, User.is_active.is_(True)))
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Email atau password salah")

    if user.totp_enabled and (
        not totp_code or not user.totp_secret or not verify_totp(user.totp_secret, totp_code)
    ):
        raise UnauthorizedError("Kode 2FA tidak valid")

    user.last_login_at = datetime.now(UTC)
    db.flush()
    return create_access_token(subject=str(user.id), company_id=str(user.company_id))
