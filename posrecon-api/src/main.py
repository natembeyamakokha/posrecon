import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from prometheus_client import make_asgi_app

from src.config import settings
from src.database import engine, Base
from src.api.v1.middleware.auth import APIKeyMiddleware
from src.api.v1.endpoints import auth, webhooks, shifts, breaks, video, cashiers, reports

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("posrecon")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("POSRecon starting up...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        from src.services.video_store import get_minio
        get_minio()
    except Exception as e:
        logger.warning(f"MinIO init skipped: {e}")
    logger.info("POSRecon ready.")
    yield
    await engine.dispose()
    logger.info("POSRecon shutdown.")


app = FastAPI(
    title="POSRecon API",
    description="Bank-Grade POS Reconciliation with Video Evidence",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(APIKeyMiddleware)

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

app.include_router(auth.router,      prefix="/v1/auth",      tags=["Auth"])
app.include_router(webhooks.router,  prefix="/v1/webhooks",  tags=["Webhooks"])
app.include_router(shifts.router,    prefix="/v1/shifts",    tags=["Shifts"])
app.include_router(breaks.router,    prefix="/v1/breaks",    tags=["Breaks"])
app.include_router(video.router,     prefix="/v1/video",     tags=["Video"])
app.include_router(cashiers.router,  prefix="/v1",           tags=["Cashiers & Terminals"])
app.include_router(reports.router,   prefix="/v1/reports",   tags=["Reports"])


@app.get("/v1/health", tags=["Health"])
async def health():
    return {"status": "healthy", "service": "posrecon", "version": settings.APP_VERSION}


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schema["components"]["securitySchemes"] = {
        "APIKeyHeader": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
        }
    }
    schema["security"] = [{"APIKeyHeader": []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
