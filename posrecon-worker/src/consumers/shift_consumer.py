"""
ShiftConsumer — listens for shift.closed events and triggers reconciliation.
"""
import asyncio, json, logging
import aio_pika

logger = logging.getLogger("posrecon.worker.shift")
RABBITMQ_URL = "amqp://posrecon:posrecon_secret@posrecon-rabbitmq:5672/"


class ShiftConsumer:
    async def run(self):
        while True:
            try:
                conn = await aio_pika.connect_robust(RABBITMQ_URL)
                async with conn:
                    channel = await conn.channel()
                    await channel.set_qos(prefetch_count=5)
                    queue = await channel.declare_queue("shift.closed", durable=True)
                    logger.info("ShiftConsumer listening on shift.closed")
                    async with queue.iterator() as q:
                        async for message in q:
                            async with message.process():
                                await self._handle(json.loads(message.body))
            except Exception as e:
                logger.error(f"ShiftConsumer error: {e} — retrying in 5s")
                await asyncio.sleep(5)

    async def _handle(self, data: dict):
        shift_id = data.get("shift_id")
        logger.info(f"Processing shift.closed: {shift_id}")
        # Call API to trigger recon
        import httpx
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.post(
                    f"http://posrecon-api:8003/v1/shifts/{shift_id}/reconcile",
                    headers={"X-API-Key": data.get("api_key", "")}
                )
                logger.info(f"Recon triggered: {r.status_code}")
        except Exception as e:
            logger.error(f"Recon trigger failed: {e}")
