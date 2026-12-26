from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.exceptions import DomainError
from server.modules.foundation.service import write_audit_log
from server.modules.inventory.models import StockBalance, StockMove


def record_stock_move(
    db: Session,
    company_id: UUID,
    actor_id: UUID | None,
    product_id: UUID,
    warehouse_id: UUID,
    qty_delta: Decimal,
    unit_cost: Decimal,
    ref_type: str,
    ref_id: str,
    allow_negative: bool = False,
) -> StockMove:
    if qty_delta == 0:
        raise DomainError("qty_delta tidak boleh nol.")

    bal = db.scalar(
        select(StockBalance)
        .where(
            StockBalance.company_id == company_id,
            StockBalance.warehouse_id == warehouse_id,
            StockBalance.product_id == product_id,
        )
        .with_for_update()
    )
    if bal is None:
        bal = StockBalance(
            company_id=company_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            qty_on_hand=Decimal("0"),
        )
        db.add(bal)
        db.flush()

    next_qty = bal.qty_on_hand + qty_delta
    if next_qty < 0 and not allow_negative:
        raise DomainError("Stok tidak mencukupi.")

    move = StockMove(
        company_id=company_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        qty_delta=qty_delta,
        unit_cost=unit_cost,
        ref_type=ref_type,
        ref_id=ref_id,
        created_by=actor_id,
    )
    db.add(move)
    bal.qty_on_hand = next_qty

    write_audit_log(
        db,
        company_id=company_id,
        actor_id=actor_id,
        action="STOCK_MOVE_RECORDED",
        entity_type="stock_move",
        entity_id=str(move.id),
        payload={"product_id": str(product_id), "qty_delta": str(qty_delta), "ref": f"{ref_type}:{ref_id}"},
    )
    return move
