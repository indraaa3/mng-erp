from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.exceptions import DomainError
from server.modules.finance.service import JournalLineInput, post_journal
from server.modules.fixed_assets.models import DepreciationLine, FixedAsset
from server.modules.foundation.service import write_audit_log


@dataclass(frozen=True)
class DepreciationAccountMap:
    depreciation_expense_account_id: UUID
    accum_depreciation_account_id: UUID


def run_monthly_depreciation(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    period_month: str,
    posting_date: date,
    accounts: DepreciationAccountMap,
) -> list[dict[str, str]]:
    assets = db.scalars(
        select(FixedAsset).where(FixedAsset.company_id == company_id, FixedAsset.status == "ACTIVE")
    ).all()
    results: list[dict[str, str]] = []

    for asset in assets:
        existing = db.scalar(
            select(DepreciationLine).where(
                DepreciationLine.company_id == company_id,
                DepreciationLine.asset_id == asset.id,
                DepreciationLine.period_month == period_month,
            )
        )
        if existing:
            continue

        max_depreciable = asset.acquisition_cost - asset.salvage_value
        remaining = max_depreciable - asset.accum_depreciation
        if remaining <= 0:
            continue

        if asset.useful_life_months <= 0:
            raise DomainError(f"Masa manfaat aset {asset.asset_code} tidak valid.")

        monthly = (max_depreciable / Decimal(asset.useful_life_months)).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        amount = min(monthly, remaining)

        journal = post_journal(
            db=db,
            company_id=company_id,
            actor_id=actor_id,
            posting_date=posting_date,
            memo=f"Depreciation {asset.asset_code} ({period_month})",
            source_type="depreciation",
            source_id=f"{asset.id}:{period_month}",
            lines=[
                JournalLineInput(
                    account_id=accounts.depreciation_expense_account_id,
                    debit=amount,
                    description="Beban penyusutan",
                ),
                JournalLineInput(
                    account_id=accounts.accum_depreciation_account_id,
                    credit=amount,
                    description="Akumulasi penyusutan",
                ),
            ],
        )

        asset.accum_depreciation += amount
        line = DepreciationLine(
            company_id=company_id,
            asset_id=asset.id,
            period_month=period_month,
            amount=amount,
            journal_id=journal.id,
            created_by=actor_id,
        )
        db.add(line)
        db.flush()
        write_audit_log(
            db,
            company_id=company_id,
            actor_id=actor_id,
            action="DEPRECIATION_POSTED",
            entity_type="fixed_asset",
            entity_id=str(asset.id),
            payload={"period_month": period_month, "amount": str(amount), "journal_number": journal.doc_number},
        )
        results.append({"asset_code": asset.asset_code, "amount": str(amount), "journal_number": journal.doc_number})

    return results
