"""
POSRecon Worker — async background job processor.
Consumes RabbitMQ events and runs scheduled tasks.
"""
import asyncio, logging
from src.consumers.shift_consumer import ShiftConsumer
from src.consumers.nvr_consumer import NVRConsumer
from src.schedules.eod_recon import schedule_eod

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("posrecon.worker")


async def main():
    logger.info("POSRecon Worker starting...")
    await asyncio.gather(
        ShiftConsumer().run(),
        NVRConsumer().run(),
        schedule_eod(),
    )


if __name__ == "__main__":
    asyncio.run(main())
