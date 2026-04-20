"""
/v1/webhooks — POS terminal and payment event intake.
Idempotency-protected. Events are stored then trigger async recon on shift close.
"""
import logging, uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.database import get_db
from src.schemas.schemas import POSEvent, PaymentEvent as PaymentEventSchema
from src.models.models import (
    Transaction, PaymentEvent, Shift, Terminal, Cashier,
    ShiftStatus, PaymentMethod
)
from src.core.idempotency import check_idempotency, store_idempotency


def _strip_tz(dt):
    """Strip timezone info — DB uses TIMESTAMP WITHOUT TIME ZONE."""
    if dt is None:
        return dt
    return dt.replace(tzinfo=None)

router = APIRouter()
logger = logging.getLogger("posrecon.webhooks")


async def _get_or_create_shift(db, terminal_ref: str, cashier_ref: str) -> Shift:
    """Find open shift or raise error."""
    result = await db.execute(
        select(Shift).join(Terminal).join(Cashier).where(
            Terminal.terminal_ref == terminal_ref,
            Cashier.cashier_ref == cashier_ref,
            Shift.status == ShiftStatus.OPEN,
        )
    )
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(400, f"No open shift for terminal {terminal_ref} / cashier {cashier_ref}")
    return shift


@router.post("/pos-event")
async def receive_pos_event(
    payload: POSEvent,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    # Idempotency check
    idem_key = payload.idempotency_key or f"{payload.terminal_id}:{payload.timestamp}"
    cached = await check_idempotency(idem_key)
    if cached:
        logger.info(f"Idempotent replay: {idem_key}")
        return cached

    # Find shift
    shift = await _get_or_create_shift(db, payload.terminal_id, payload.cashier_id)

    # Persist transaction
    txn = Transaction(
        shift_id        = shift.id,
        terminal_ref    = payload.terminal_id,
        cashier_ref     = payload.cashier_id,
        event_type      = payload.event_type,
        receipt_ref     = payload.receipt_ref or f"RCP-{uuid.uuid4().hex[:8].upper()}",
        items           = [i.model_dump(mode="json") for i in payload.items],
        receipt_total   = payload.receipt_total,
        payment_method  = PaymentMethod(payload.payment_method.value),
        mpesa_ref       = payload.mpesa_ref,
        currency        = payload.currency,
        timestamp       = _strip_tz(payload.timestamp),
        is_void         = payload.is_void,
        void_reason     = payload.void_reason,
        approved_by     = payload.approved_by,
        idempotency_key = idem_key,
        raw_payload     = payload.model_dump(mode="json"),
    )
    db.add(txn)
    await db.flush()

    result = {"txn_id": txn.id, "shift_id": shift.id, "shift_ref": shift.shift_ref, "status": "accepted"}
    await store_idempotency(idem_key, result)
    logger.info(f"POS event accepted: {txn.id} shift={shift.shift_ref}")
    return result


@router.post("/payment-event")
async def receive_payment_event(
    payload: PaymentEventSchema,
    db: AsyncSession = Depends(get_db),
):
    event = PaymentEvent(
        payment_method = PaymentMethod(payload.payment_method.value),
        external_ref   = payload.external_ref,
        amount         = payload.amount,
        currency       = payload.currency,
        status         = payload.status,
        terminal_ref   = payload.terminal_id,
        timestamp      = _strip_tz(payload.timestamp),
        raw_payload    = payload.model_dump(mode="json"),
    )
    db.add(event)
    await db.flush()
    logger.info(f"Payment event: {payload.payment_method} ref={payload.external_ref} status={payload.status}")
    return {"event_id": event.id, "status": "accepted"}