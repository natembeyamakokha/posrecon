"""
EOD Scheduler — triggers shift reconciliation at 16:30 EAT daily.
"""
import asyncio, logging
from datetime import datetime
import pytz

logger = logging.getLogger("posrecon.worker.schedule")
EAT = pytz.timezone("Africa/Nairobi")


async def schedule_eod():
    logger.info("EOD scheduler started")
    while True:
        now_eat = datetime.now(EAT)
        # Run at 16:30 EAT
        target = now_eat.replace(hour=16, minute=30, second=0, microsecond=0)
        if now_eat >= target:
            # Already past today's target — sleep until tomorrow
            await asyncio.sleep(86400 - (now_eat - target).seconds)
            continue

        wait_sec = (target - now_eat).total_seconds()
        logger.info(f"EOD recon scheduled in {wait_sec/3600:.1f} hours")
        await asyncio.sleep(wait_sec)

        logger.info("Running EOD reconciliation sweep...")
        await _run_eod_sweep()
        await asyncio.sleep(60)  # Prevent double-firing


async def _run_eod_sweep():
    import httpx
    try:
        async with httpx.AsyncClient(base_url="http://posrecon-api:8003", timeout=300) as client:
            # Get all open shifts
            r = await client.get("/v1/shifts?limit=100", headers={"X-API-Key": "internal"})
            if r.status_code != 200:
                logger.error(f"Failed to fetch shifts: {r.status_code}")
                return
            shifts = [s for s in r.json() if s.get("status") == "open"]
            logger.info(f"EOD: {len(shifts)} open shifts to reconcile")
            for shift in shifts:
                try:
                    await client.post(
                        f"/v1/shifts/{shift['id']}/reconcile",
                        headers={"X-API-Key": "internal"}
                    )
                    logger.info(f"EOD recon queued: {shift['shift_ref']}")
                except Exception as e:
                    logger.error(f"EOD recon error for {shift['shift_ref']}: {e}")
    except Exception as e:
        logger.error(f"EOD sweep error: {e}")
