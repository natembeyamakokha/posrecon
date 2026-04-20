"""
Video store — MinIO/S3 clip upload.
Gracefully disabled when MINIO_ENDPOINT is not configured.
"""
import hashlib, io, logging
from datetime import timedelta
from src.config import settings

logger = logging.getLogger("posrecon.video_store")
_client = None


def get_minio():
    global _client
    if not settings.minio_enabled:
        return None
    if _client is None:
        from minio import Minio
        _client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        try:
            if not _client.bucket_exists(settings.MINIO_BUCKET):
                _client.make_bucket(settings.MINIO_BUCKET)
                logger.info(f"Created bucket: {settings.MINIO_BUCKET}")
        except Exception as e:
            logger.warning(f"MinIO bucket init: {e}")
    return _client


async def upload_clip(object_name: str, file_path: str):
    client = get_minio()
    if not client:
        logger.info("MinIO not configured — skipping clip upload")
        return object_name, "no-minio"
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        data = f.read()
        sha256.update(data)
    client.put_object(
        settings.MINIO_BUCKET, object_name,
        io.BytesIO(data), length=len(data), content_type="video/mp4",
    )
    return object_name, sha256.hexdigest()


def get_presigned_url(object_name: str, expires_hours: int = 2) -> str:
    client = get_minio()
    if not client:
        return ""
    try:
        return client.presigned_get_object(
            settings.MINIO_BUCKET, object_name,
            expires=timedelta(hours=expires_hours),
        )
    except Exception as e:
        logger.error(f"Presigned URL error: {e}")
        return ""
