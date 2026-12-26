from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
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


def _quantize_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def run_monthly_depreciation(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    period_month: str,
    posting_date: date,
    accounts: DepreciationAccountMap,
) -> list[dict[str, str]]:
    assets = db.scalars(
        select(FixedAsset)
        .where(
            FixedAsset.company_id == company_id,
            FixedAsset.status == "ACTIVE",
            FixedAsset.useful_life_months > 0,
        )
        .order_by(FixedAsset.acquisition_date.asc())
    ).all()

    results: list[dict[str, str]] = []
    for asset in assets:
        existing = db.scalar(
            select(DepreciationLine).where(
                DepreciationLine.asset_id == asset.id,
                DepreciationLine.period_month == period_month,
            )
        )
        if existing is not None:
            continue

        max_depreciable = max(Decimal(0), asset.acquisition_cost - asset.salvage_value)
        remaining = max(Decimal(0), max_depreciable - asset.accum_depreciation)
        if remaining <= 0:
            asset.status = "FULLY_DEPRECIATED"
            continue

        monthly_amount = _quantize_money(
            (asset.acquisition_cost - asset.salvage_value) / Decimal(asset.useful_life_months)
        )
        amount = min(monthly_amount, remaining)
        if amount <= 0:
            continue

        journal = post_journal(
            db=db,
            company_id=company_id,
            actor_id=actor_id,
            posting_date=posting_date,
            memo=f"Penyusutan aset {asset.code} ({period_month})",
            lines=[
                JournalLineInput(
                    account_id=accounts.depreciation_expense_account_id,
                    debit=amount,
                    credit=Decimal(0),
                    description=f"Beban penyusutan {asset.name}",
                ),
                JournalLineInput(
                    account_id=accounts.accum_depreciation_account_id,
                    debit=Decimal(0),
                    credit=amount,
                    description=f"Akumulasi penyusutan {asset.name}",
                ),
            ],
        )

        line = DepreciationLine(
            company_id=company_id,
            asset_id=asset.id,
            period_month=period_month,
            amount=amount,
            journal_id=journal.id,
        )
        db.add(line)
        asset.accum_depreciation = _quantize_money(asset.accum_depreciation + amount)
        if asset.accum_depreciation >= max_depreciable:
            asset.status = "FULLY_DEPRECIATED"

        results.append({
            "asset_id": str(asset.id),
            "asset_code": asset.code,
            "period_month": period_month,
            "amount": str(amount),
            "journal_id": str(journal.id),
        })

    if results:
        write_audit_log(
            db,
            company_id=company_id,
            actor_id=actor_id,
            action="FIXED_ASSET_DEPRECIATION_POSTED",
            entity_type="depreciation_run",
            entity_id=period_month,
            payload={"period_month": period_month, "count": len(results)},
        )

    return results
