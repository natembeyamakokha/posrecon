import hashlib, logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.models import APIKey

logger = logging.getLogger("posrecon.auth")

PUBLIC = {"/v1/health", "/docs", "/redoc", "/openapi.json", "/metrics"}
AUTH_PREFIX = {"/v1/auth"}


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if any(path.startswith(p) for p in PUBLIC | AUTH_PREFIX):
            return await call_next(request)

        raw = (request.headers.get("X-API-Key") or
               request.headers.get("Authorization", "").replace("Bearer ", ""))
        if not raw:
            return JSONResponse({"detail": "Missing X-API-Key"}, status_code=401)

        key_hash = hashlib.sha256(raw.encode()).hexdigest()
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
            )
            key_obj = result.scalar_one_or_none()

        if not key_obj:
            return JSONResponse({"detail": "Invalid or inactive API key"}, status_code=401)

        request.state.api_key = key_obj
        return await call_next(request)
