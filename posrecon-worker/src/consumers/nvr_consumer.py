"""
NVRConsumer — listens for video.extract events and pulls clips from NVR.
"""
import asyncio, json, logging
import aio_pika

logger = logging.getLogger("posrecon.worker.nvr")
RABBITMQ_URL = "amqp://posrecon:posrecon_secret@posrecon-rabbitmq:5672/"


class NVRConsumer:
    async def run(self):
        while True:
            try:
                conn = await aio_pika.connect_robust(RABBITMQ_URL)
                async with conn:
                    channel = await conn.channel()
                    await channel.set_qos(prefetch_count=2)
                    queue = await channel.declare_queue("video.extract", durable=True)
                    logger.info("NVRConsumer listening on video.extract")
                    async with queue.iterator() as q:
                        async for message in q:
                            async with message.process():
                                await self._handle(json.loads(message.body))
            except Exception as e:
                logger.error(f"NVRConsumer error: {e} — retrying in 5s")
                await asyncio.sleep(5)

    async def _handle(self, data: dict):
        break_id = data.get("break_id")
        logger.info(f"Extracting clip for break: {break_id}")
        import httpx
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                r = await client.post(
                    f"http://posrecon-api:8003/v1/video/{break_id}/extract-clip",
                    headers={"X-API-Key": data.get("api_key", "")}
                )
                logger.info(f"Clip extraction triggered: {r.status_code}")
        except Exception as e:
            logger.error(f"Clip extraction failed: {e}")
