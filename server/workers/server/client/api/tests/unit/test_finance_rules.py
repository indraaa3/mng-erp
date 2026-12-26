from decimal import Decimal
from uuid import uuid4

import pytest

from server.core.exceptions import DomainError
from server.modules.finance.service import JournalLineInput


def test_journal_line_validation_concept() -> None:
    line = JournalLineInput(account_id=uuid4(), debit=Decimal("100.0000"), credit=Decimal("0"))
    assert line.debit == Decimal("100.0000")
    assert line.credit == Decimal("0")


def test_domain_error_message() -> None:
    with pytest.raises(DomainError, match="seimbang"):
        raise DomainError("Jurnal tidak seimbang")
