import hashlib, secrets, logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.database import get_db
from src.models.models import APIKey
from src.schemas.schemas import APIKeyCreate, APIKeyResponse
from src.core.security import hash_api_key, generate_api_key

router = APIRouter()
logger = logging.getLogger("posrecon.auth")


@router.post("/keys", response_model=APIKeyResponse)
async def create_api_key(payload: APIKeyCreate, db: AsyncSession = Depends(get_db)):
    raw_key  = generate_api_key()
    key_hash = hash_api_key(raw_key)
    prefix   = raw_key[:12]
    obj = APIKey(key_hash=key_hash, key_prefix=prefix,
                 name=payload.name, rate_limit=payload.rate_limit)
    db.add(obj)
    await db.flush()
    logger.info(f"API key created: {prefix}*** '{payload.name}'")
    return APIKeyResponse(id=obj.id, key=raw_key, key_prefix=prefix,
                          name=payload.name, created_at=obj.created_at)


@router.get("/keys")
async def list_keys(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).where(APIKey.is_active == True))
    return [{"id": k.id, "prefix": k.key_prefix, "name": k.name, "created_at": k.created_at}
            for k in result.scalars().all()]


@router.delete("/keys/{key_id}")
async def revoke_key(key_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).where(APIKey.id == key_id))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(404, "Key not found")
    obj.is_active = False
    return {"detail": "Revoked"}
