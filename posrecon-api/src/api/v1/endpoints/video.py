import asyncio, logging, tempfile, os
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.database import get_db
from src.models.models import Break, VideoClip
from src.services.nvr import get_nvr_adapter
from src.services.video_store import upload_clip, get_presigned_url
from src.config import settings

router = APIRouter()
logger = logging.getLogger("posrecon.video")


@router.get("/{break_id}/clip")
async def get_clip_url(break_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Break).where(Break.id == break_id))
    brk = result.scalar_one_or_none()
    if not brk:
        raise HTTPException(404, "Break not found")

    if not brk.video_clip_id:
        raise HTTPException(404, "No video clip attached to this break")

    clip = await db.get(VideoClip, brk.video_clip_id)
    if not clip:
        raise HTTPException(404, "Clip record not found")

    if not clip.minio_path:
        raise HTTPException(202, "Clip is still being extracted")

    url = get_presigned_url(clip.minio_path, expires_hours=2)
    return {
        "break_id":      break_id,
        "clip_id":       clip.id,
        "camera_id":     clip.camera_id,
        "clip_start":    clip.clip_start,
        "clip_end":      clip.clip_end,
        "duration_sec":  clip.duration_sec,
        "presigned_url": url,
        "sha256":        clip.sha256_hash,
        "expires_in":    "2 hours",
    }


@router.post("/{break_id}/extract-clip")
async def trigger_clip_extraction(
    break_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Break).where(Break.id == break_id))
    brk = result.scalar_one_or_none()
    if not brk:
        raise HTTPException(404, "Break not found")

    if not brk.event_timestamp:
        raise HTTPException(400, "Break has no event_timestamp — cannot extract clip")

    # Find camera for terminal
    from src.models.models import Terminal
    term_result = await db.execute(
        select(Terminal).where(Terminal.terminal_ref == brk.terminal_ref)
    )
    terminal = term_result.scalar_one_or_none()
    camera_id = terminal.camera_id if terminal else brk.terminal_ref

    clip_start = brk.event_timestamp - timedelta(seconds=30)
    clip_end   = brk.event_timestamp + timedelta(seconds=60)

    # Create pending clip record
    clip = VideoClip(
        camera_id  = camera_id,
        clip_start = clip_start,
        clip_end   = clip_end,
        duration_sec = settings.CLIP_DURATION_SECONDS,
        extraction_status = "pending",
    )
    db.add(clip)
    await db.flush()
    brk.video_clip_id = clip.id
    await db.commit()

    background_tasks.add_task(_extract_clip, clip.id, camera_id, clip_start, clip_end)
    return {"clip_id": clip.id, "status": "extraction_queued"}


async def _extract_clip(clip_id: str, camera_id: str, start_ts: datetime, end_ts: datetime):
    from src.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        clip = await db.get(VideoClip, clip_id)
        if not clip:
            return

        clip.extraction_status = "extracting"
        await db.commit()

        nvr    = get_nvr_adapter()
        suffix = f"{clip_id}.mp4"
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
            tmp_path = f.name

        try:
            ok = await nvr.extract_clip(camera_id, start_ts, end_ts, tmp_path)
            if not ok:
                clip.extraction_status = "failed"
                await db.commit()
                return

            obj_name = f"clips/{clip_id[:8]}/{suffix}"
            path, sha256 = await upload_clip(obj_name, tmp_path)
            clip.minio_path       = path
            clip.sha256_hash      = sha256
            clip.extraction_status = "ready"
            logger.info(f"Clip ready: {clip_id}")
        except Exception as e:
            logger.error(f"Clip extraction error {clip_id}: {e}")
            clip.extraction_status = "failed"
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            await db.commit()
