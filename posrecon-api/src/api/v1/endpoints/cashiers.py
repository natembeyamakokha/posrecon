import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.database import get_db
from src.models.models import Cashier, Terminal, Shift, Break, Transaction
from src.schemas.schemas import CashierCreate, TerminalCreate

router = APIRouter()
logger = logging.getLogger("posrecon.cashiers")


# ── Cashiers ──────────────────────────────────────────────────────────────────
@router.post("/cashiers")
async def create_cashier(payload: CashierCreate, db: AsyncSession = Depends(get_db)):
    obj = Cashier(cashier_ref=payload.cashier_ref, full_name=payload.full_name,
                  employee_id=payload.employee_id)
    db.add(obj)
    await db.flush()
    return {"id": obj.id, "cashier_ref": obj.cashier_ref, "full_name": obj.full_name}


@router.get("/cashiers")
async def list_cashiers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cashier).where(Cashier.is_active == True))
    return [{"id": c.id, "cashier_ref": c.cashier_ref, "full_name": c.full_name}
            for c in result.scalars().all()]


@router.get("/cashiers/{cashier_ref}/timeline")
async def cashier_timeline(cashier_ref: str, shift_id: str | None = None,
                            db: AsyncSession = Depends(get_db)):
    """Full cashier activity timeline: transactions + breaks for a shift."""
    q = select(Transaction).where(Transaction.cashier_ref == cashier_ref)
    if shift_id:
        q = q.where(Transaction.shift_id == shift_id)
    q = q.order_by(Transaction.timestamp)

    txn_result = await db.execute(q)
    transactions = txn_result.scalars().all()

    bq = select(Break).where(Break.cashier_ref == cashier_ref)
    if shift_id:
        bq = bq.where(Break.shift_id == shift_id)
    brk_result = await db.execute(bq)
    breaks = brk_result.scalars().all()

    return {
        "cashier_ref":    cashier_ref,
        "shift_id":       shift_id,
        "transaction_count": len(transactions),
        "break_count":    len(breaks),
        "transactions": [
            {
                "id": t.id, "event_type": t.event_type, "receipt_ref": t.receipt_ref,
                "amount": str(t.receipt_total), "payment_method": t.payment_method,
                "timestamp": t.timestamp, "is_void": t.is_void,
            }
            for t in transactions
        ],
        "breaks": [
            {
                "break_ref": b.break_ref, "break_type": b.break_type,
                "severity": b.severity, "status": b.status,
                "amount": str(b.amount) if b.amount else None,
                "event_timestamp": b.event_timestamp,
            }
            for b in breaks
        ],
    }


# ── Terminals ─────────────────────────────────────────────────────────────────
@router.post("/terminals")
async def create_terminal(payload: TerminalCreate, db: AsyncSession = Depends(get_db)):
    obj = Terminal(terminal_ref=payload.terminal_ref, name=payload.name,
                   location=payload.location, camera_id=payload.camera_id,
                   camera_type=payload.camera_type)
    db.add(obj)
    await db.flush()
    return {"id": obj.id, "terminal_ref": obj.terminal_ref, "camera_id": obj.camera_id}


@router.get("/terminals")
async def list_terminals(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Terminal).where(Terminal.is_active == True))
    return [{"id": t.id, "terminal_ref": t.terminal_ref, "name": t.name,
             "location": t.location, "camera_id": t.camera_id}
            for t in result.scalars().all()]
