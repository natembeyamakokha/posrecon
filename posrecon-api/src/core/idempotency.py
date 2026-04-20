import json
import redis.asyncio as aioredis
from src.config import settings

_redis = None


async def get_redis():
    global _redis
    if _redis is None:
        _redis = await aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


async def check_idempotency(key: str) -> dict | None:
    r = await get_redis()
    val = await r.get(f"idempotency:{key}")
    return json.loads(val) if val else None


async def store_idempotency(key: str, result: dict, ttl_seconds: int = 86400):
    r = await get_redis()
    await r.setex(f"idempotency:{key}", ttl_seconds, json.dumps(result, default=str))


async def cache_set(key: str, value: dict, ttl: int = 300):
    r = await get_redis()
    await r.setex(f"cache:{key}", ttl, json.dumps(value, default=str))


async def cache_get(key: str) -> dict | None:
    r = await get_redis()
    val = await r.get(f"cache:{key}")
    return json.loads(val) if val else None
