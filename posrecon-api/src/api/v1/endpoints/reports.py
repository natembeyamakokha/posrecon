import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.database import get_db
from src.models.models import ReconSession, Break, Shift, Transaction

router = APIRouter()
logger = logging.getLogger("posrecon.reports")


@router.get("/shift/{shift_id}")
async def shift_report(shift_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Shift).where(Shift.id == shift_id))
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(404, "Shift not found")

    recon_result = await db.execute(
        select(ReconSession).where(ReconSession.shift_id == shift_id)
        .order_by(ReconSession.started_at.desc()).limit(1)
    )
    recon = recon_result.scalar_one_or_none()

    breaks_result = await db.execute(
        select(Break).where(Break.shift_id == shift_id)
        .order_by(Break.severity)
    )
    breaks = breaks_result.scalars().all()

    txn_count = await db.scalar(
        select(func.count()).where(Transaction.shift_id == shift_id)
    )

    return {
        "shift_id":     shift_id,
        "shift_ref":    shift.shift_ref,
        "status":       shift.status,
        "opened_at":    shift.opened_at,
        "closed_at":    shift.closed_at,
        "opening_float": str(shift.opening_float or 0),
        "closing_float": str(shift.closing_float or 0),
        "match_rate":   float(shift.match_rate or 0),
        "risk_rating":  shift.risk_rating,
        "break_count":  shift.break_count,
        "total_transactions": txn_count,
        "recon_session": {
            "session_ref":   recon.session_ref if recon else None,
            "processing_ms": recon.processing_ms if recon else None,
            "summary":       recon.summary if recon else {},
        } if recon else None,
        "breaks": [
            {
                "break_ref":  b.break_ref,
                "break_type": b.break_type,
                "severity":   b.severity,
                "status":     b.status,
                "amount":     str(b.amount) if b.amount else None,
                "cashier_ref": b.cashier_ref,
                "root_cause": b.root_cause,
                "video_clip_id": b.video_clip_id,
            }
            for b in breaks
        ],
    }


@router.get("/dashboard")
async def dashboard_summary(db: AsyncSession = Depends(get_db)):
    """Aggregate stats for the dashboard."""
    open_breaks = await db.scalar(
        select(func.count()).select_from(Break).where(Break.status == "open")
    )
    critical_breaks = await db.scalar(
        select(func.count()).select_from(Break).where(
            Break.status == "open", Break.severity == "critical"
        )
    )
    total_shifts = await db.scalar(select(func.count()).select_from(Shift))
    recent_sessions = await db.execute(
        select(ReconSession).order_by(ReconSession.started_at.desc()).limit(5)
    )
    sessions = recent_sessions.scalars().all()

    return {
        "open_breaks":     open_breaks,
        "critical_breaks": critical_breaks,
        "total_shifts":    total_shifts,
        "recent_sessions": [
            {
                "session_ref": s.session_ref,
                "match_rate":  float(s.match_rate or 0),
                "break_count": s.break_count,
                "started_at":  s.started_at,
            }
            for s in sessions
        ],
    }
