import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from src.database import get_db
from src.models.models import Break, BreakComment, BreakStatus, BreakSeverity
from src.schemas.schemas import BreakUpdate, BreakComment as BreakCommentSchema

router = APIRouter()
logger = logging.getLogger("posrecon.breaks")


@router.get("")
async def list_breaks(
    status: str | None = Query(None),
    severity: str | None = Query(None),
    shift_id: str | None = Query(None),
    cashier_ref: str | None = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
):
    q = select(Break)
    filters = []
    if status:      filters.append(Break.status   == BreakStatus(status))
    if severity:    filters.append(Break.severity  == BreakSeverity(severity))
    if shift_id:    filters.append(Break.shift_id  == shift_id)
    if cashier_ref: filters.append(Break.cashier_ref == cashier_ref)
    if filters:     q = q.where(and_(*filters))
    q = q.order_by(Break.created_at.desc()).limit(limit)

    result = await db.execute(q)
    breaks = result.scalars().all()
    return [
        {
            "id": b.id, "break_ref": b.break_ref, "shift_id": b.shift_id,
            "break_type": b.break_type, "severity": b.severity, "status": b.status,
            "amount": str(b.amount) if b.amount else None, "currency": b.currency,
            "cashier_ref": b.cashier_ref, "terminal_ref": b.terminal_ref,
            "description": b.description, "root_cause": b.root_cause,
            "recommended_action": b.recommended_action,
            "video_clip_id": b.video_clip_id,
            "assigned_to": b.assigned_to,
            "event_timestamp": b.event_timestamp,
            "created_at": b.created_at, "updated_at": b.updated_at,
        }
        for b in breaks
    ]


@router.get("/{break_id}")
async def get_break(break_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Break).where(Break.id == break_id))
    b = result.scalar_one_or_none()
    if not b:
        raise HTTPException(404, "Break not found")
    return b


@router.patch("/{break_id}")
async def update_break(break_id: str, payload: BreakUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Break).where(Break.id == break_id))
    b = result.scalar_one_or_none()
    if not b:
        raise HTTPException(404, "Break not found")
    if payload.status:
        b.status = BreakStatus(payload.status)
        if payload.status == "resolved":  b.resolved_at  = datetime.utcnow()
        if payload.status == "escalated": b.escalated_at = datetime.utcnow()
    if payload.assigned_to:       b.assigned_to       = payload.assigned_to
    if payload.resolution_notes:  b.resolution_notes  = payload.resolution_notes
    await db.commit()
    return {"detail": "Updated", "break_id": break_id, "status": str(b.status)}


@router.post("/{break_id}/escalate")
async def escalate_break(break_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Break).where(Break.id == break_id))
    b = result.scalar_one_or_none()
    if not b:
        raise HTTPException(404, "Break not found")
    b.status       = BreakStatus.ESCALATED
    b.escalated_at = datetime.utcnow()
    await db.commit()
    logger.warning(f"Break {b.break_ref} escalated")
    return {"detail": "Escalated", "break_ref": b.break_ref}


@router.post("/{break_id}/comments")
async def add_comment(break_id: str, payload: BreakCommentSchema, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Break).where(Break.id == break_id))
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Break not found")
    comment = BreakComment(break_id=break_id, author=payload.author, comment=payload.comment)
    db.add(comment)
    await db.flush()
    return {"comment_id": comment.id}


@router.get("/{break_id}/comments")
async def list_comments(break_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BreakComment).where(BreakComment.break_id == break_id)
        .order_by(BreakComment.created_at)
    )
    return [{"id": c.id, "author": c.author, "comment": c.comment, "created_at": c.created_at}
            for c in result.scalars().all()]
