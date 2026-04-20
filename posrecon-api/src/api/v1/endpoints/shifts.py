import uuid, logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.database import get_db
from src.models.models import (
    Shift, Terminal, Cashier, Transaction, PaymentEvent,
    ReconSession, Break, BreakType, BreakSeverity, BreakStatus, ShiftStatus
)
from src.schemas.schemas import ShiftOpen, ShiftClose
from src.agents.orchestrator import ReconOrchestrator

router = APIRouter()
logger = logging.getLogger("posrecon.shifts")
orchestrator = ReconOrchestrator()


@router.post("")
async def open_shift(payload: ShiftOpen, db: AsyncSession = Depends(get_db)):
    # Resolve terminal
    result = await db.execute(select(Terminal).where(Terminal.terminal_ref == payload.terminal_ref))
    terminal = result.scalar_one_or_none()
    if not terminal:
        raise HTTPException(404, f"Terminal {payload.terminal_ref} not found")

    # Resolve cashier
    result = await db.execute(select(Cashier).where(Cashier.cashier_ref == payload.cashier_ref))
    cashier = result.scalar_one_or_none()
    if not cashier:
        raise HTTPException(404, f"Cashier {payload.cashier_ref} not found")

    shift_ref = f"SHIFT-{datetime.utcnow().strftime('%Y%m%d')}-{payload.terminal_ref}"
    shift = Shift(
        shift_ref     = shift_ref,
        terminal_id   = terminal.id,
        cashier_id    = cashier.id,
        status        = ShiftStatus.OPEN,
        opened_at     = datetime.utcnow(),
        opening_float = payload.opening_float,
    )
    db.add(shift)
    await db.flush()
    logger.info(f"Shift opened: {shift_ref}")
    return {"shift_id": shift.id, "shift_ref": shift_ref, "status": "open"}


@router.post("/{shift_id}/close")
async def close_shift(
    shift_id: str,
    payload: ShiftClose,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Shift).where(Shift.id == shift_id))
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(404, "Shift not found")
    if shift.status != ShiftStatus.OPEN:
        raise HTTPException(400, f"Shift is {shift.status}, not open")

    shift.status        = ShiftStatus.CLOSED
    shift.closed_at     = datetime.utcnow()
    shift.closing_float = payload.closing_float
    await db.flush()

    # Trigger recon in background
    background_tasks.add_task(_run_recon, shift_id)
    logger.info(f"Shift {shift.shift_ref} closed — recon queued")
    return {"shift_id": shift_id, "status": "closed", "recon": "queued"}


async def _run_recon(shift_id: str):
    from src.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        # Load shift
        result = await db.execute(select(Shift).where(Shift.id == shift_id))
        shift = result.scalar_one_or_none()
        if not shift:
            return

        # Load terminal/cashier refs
        terminal = await db.get(Terminal, shift.terminal_id)
        cashier  = await db.get(Cashier, shift.cashier_id)

        # Load transactions
        txn_result = await db.execute(
            select(Transaction).where(Transaction.shift_id == shift_id)
        )
        txns = txn_result.scalars().all()

        # Load payment events for the shift time window
        pe_result = await db.execute(
            select(PaymentEvent).where(
                PaymentEvent.terminal_ref == terminal.terminal_ref,
                PaymentEvent.timestamp >= shift.opened_at,
                PaymentEvent.timestamp <= (shift.closed_at or datetime.utcnow()),
            )
        )
        payment_events = pe_result.scalars().all()

        shift_dict = {
            "shift_ref":     shift.shift_ref,
            "cashier_ref":   cashier.cashier_ref if cashier else "",
            "terminal_ref":  terminal.terminal_ref if terminal else "",
            "opened_at":     shift.opened_at,
            "closed_at":     shift.closed_at,
            "opening_float": shift.opening_float,
            "closing_float": shift.closing_float,
            "expected_cash": shift.expected_cash,
        }
        txn_dicts = [
            {
                "event_type":    t.event_type,
                "receipt_ref":   t.receipt_ref,
                "items":         t.items,
                "receipt_total": t.receipt_total,
                "payment_method": t.payment_method.value,
                "mpesa_ref":     t.mpesa_ref,
                "currency":      t.currency,
                "timestamp":     t.timestamp,
                "is_void":       t.is_void,
                "void_reason":   t.void_reason,
                "approved_by":   t.approved_by,
                "cashier_ref":   t.cashier_ref,
                "terminal_ref":  t.terminal_ref,
            }
            for t in txns
        ]
        pe_dicts = [
            {
                "external_ref": pe.external_ref,
                "amount":       pe.amount,
                "currency":     pe.currency,
                "status":       pe.status,
                "payment_method": pe.payment_method.value,
                "timestamp":    pe.timestamp,
            }
            for pe in payment_events
        ]

        result_data = await orchestrator.run(shift_dict, txn_dicts, pe_dicts)

        # Persist recon session
        session_obj = ReconSession(
            shift_id     = shift_id,
            session_ref  = result_data["session_ref"],
            status       = "completed",
            total_txns   = result_data["total_txns"],
            matched_txns = result_data["matched_txns"],
            match_rate   = result_data["match_rate"],
            break_count  = result_data["break_count"],
            processing_ms = result_data["processing_ms"],
            summary      = result_data["summary"],
            completed_at = datetime.utcnow(),
        )
        db.add(session_obj)

        # Persist breaks
        for b in result_data["breaks"]:
            try:
                break_obj = Break(
                    break_ref    = f"BRK-POS-{uuid.uuid4().hex[:8].upper()}",
                    shift_id     = shift_id,
                    break_type   = BreakType(b["break_type"]),
                    severity     = BreakSeverity(b.get("severity", "medium")),
                    status       = BreakStatus.OPEN,
                    amount       = b.get("amount"),
                    currency     = b.get("currency", "KES"),
                    cashier_ref  = b.get("cashier_ref"),
                    terminal_ref = b.get("terminal_ref"),
                    transaction_ref = b.get("transaction_ref"),
                    description  = b.get("description"),
                    root_cause   = b.get("root_cause"),
                    recommended_action = b.get("recommended_action"),
                    event_timestamp = (datetime.fromisoformat(b["event_timestamp"])
                                       if b.get("event_timestamp") else None),
                )
                db.add(break_obj)
            except Exception as e:
                logger.error(f"Break persist error: {e} — {b}")

        # Update shift
        shift.status      = ShiftStatus.RECONCILED
        shift.match_rate  = result_data["match_rate"]
        shift.break_count = result_data["break_count"]
        shift.risk_rating = result_data["risk_rating"]

        await db.commit()
        logger.info(f"Recon complete: {result_data['session_ref']} match={result_data['match_rate']}%")


@router.get("")
async def list_shifts(limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Shift).order_by(Shift.created_at.desc()).limit(limit)
    )
    shifts = result.scalars().all()
    return [
        {
            "id": s.id, "shift_ref": s.shift_ref, "status": s.status,
            "opened_at": s.opened_at, "closed_at": s.closed_at,
            "match_rate": float(s.match_rate or 0),
            "break_count": s.break_count, "risk_rating": s.risk_rating,
        }
        for s in shifts
    ]


@router.get("/{shift_id}")
async def get_shift(shift_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Shift).where(Shift.id == shift_id))
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(404, "Shift not found")
    return shift


@router.post("/{shift_id}/reconcile")
async def manual_reconcile(shift_id: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(_run_recon, shift_id)
    return {"shift_id": shift_id, "recon": "queued"}
