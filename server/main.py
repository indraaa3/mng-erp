from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from server.core.config import settings
from server.core.database import get_db
from server.core.exceptions import DomainError
from server.core.posting import atomic_tx
from server.modules.finance.service import JournalLineInput, post_journal, reverse_journal
from server.modules.fixed_assets.service import DepreciationAccountMap, run_monthly_depreciation
from server.modules.hr.service import PayrollAccountMap, post_payroll_run
from server.modules.pos.service import sync_offline_pos_order
from server.modules.purchasing.service import GoodsReceiptAccountMap, post_goods_receipt
from server.modules.sales.service import SalesInvoiceAccountMap
from server.modules.tax_id.service import create_tax_invoice, export_coretax_csv

DbSession = Annotated[Session, Depends(get_db)]
