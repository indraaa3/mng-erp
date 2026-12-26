from collections.abc import Iterator
from contextlib import contextmanager

from server.core.exceptions import DomainError
from sqlalchemy.orm import Session

from server.core.base_model import DocStatus, PostedDocumentMixin


@contextmanager
def atomic_tx(db: Session) -> Iterator[Session]:
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def assert_mutable_draft(doc: PostedDocumentMixin) -> None:
    if doc.status == DocStatus.POSTED:
        raise DomainError("Dokumen POSTED tidak boleh diubah atau dihapus. Gunakan reversal/void.")
