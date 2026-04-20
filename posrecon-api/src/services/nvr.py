import asyncio, logging, os, tempfile
from datetime import datetime
from abc import ABC, abstractmethod
from src.config import settings

logger = logging.getLogger("posrecon.nvr")


class NVRAdapter(ABC):
    @abstractmethod
    async def extract_clip(self, camera_id: str, start_ts: datetime, end_ts: datetime, output_path: str) -> bool:
        pass

    async def health_check(self) -> bool:
        return True


class RTSPAdapter(NVRAdapter):
    """Generic RTSP — uses ffmpeg to extract clip segment."""

    def rtsp_url(self, camera_id: str) -> str:
        return (f"rtsp://{settings.NVR_USERNAME}:{settings.NVR_PASSWORD}"
                f"@{settings.NVR_HOST}:{settings.NVR_PORT}/{camera_id}")

    async def extract_clip(self, camera_id: str, start_ts: datetime, end_ts: datetime, output_path: str) -> bool:
        duration = int((end_ts - start_ts).total_seconds())
        url = self.rtsp_url(camera_id)
        cmd = [
            "ffmpeg", "-y",
            "-rtsp_transport", "tcp",
            "-i", url,
            "-ss", "0",
            "-t", str(duration),
            "-c", "copy",
            "-movflags", "+faststart",
            output_path,
        ]
        logger.info(f"RTSP extract: camera={camera_id} duration={duration}s")
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            if proc.returncode != 0:
                logger.error(f"ffmpeg error: {stderr.decode()[-500:]}")
                return False
            return os.path.exists(output_path)
        except asyncio.TimeoutError:
            logger.error("ffmpeg timeout")
            return False
        except Exception as e:
            logger.error(f"RTSP extract error: {e}")
            return False


class HikvisionAdapter(NVRAdapter):
    """Hikvision ISAPI REST — playback download."""

    def __init__(self):
        self.base = f"http://{settings.NVR_HOST}"
        self.auth = (settings.NVR_USERNAME, settings.NVR_PASSWORD)

    async def extract_clip(self, camera_id: str, start_ts: datetime, end_ts: datetime, output_path: str) -> bool:
        import httpx
        fmt = "%Y%m%dT%H%M%SZ"
        url = (f"{self.base}/ISAPI/ContentMgmt/download?channel={camera_id}"
               f"&startTime={start_ts.strftime(fmt)}&endTime={end_ts.strftime(fmt)}")
        try:
            async with httpx.AsyncClient(auth=self.auth, timeout=120) as client:
                async with client.stream("GET", url) as r:
                    r.raise_for_status()
                    with open(output_path, "wb") as f:
                        async for chunk in r.aiter_bytes(8192):
                            f.write(chunk)
            return os.path.exists(output_path)
        except Exception as e:
            logger.error(f"Hikvision download error: {e}")
            return False


class DahuaAdapter(NVRAdapter):
    """Dahua OpenAPI clip download."""

    async def extract_clip(self, camera_id: str, start_ts: datetime, end_ts: datetime, output_path: str) -> bool:
        # Implement via Dahua SOAP/REST SDK
        logger.warning("DahuaAdapter: not yet configured — falling back to RTSP")
        return await RTSPAdapter().extract_clip(camera_id, start_ts, end_ts, output_path)


class SimulatedNVRAdapter(NVRAdapter):
    """Development/test stub — creates a placeholder file."""

    async def extract_clip(self, camera_id: str, start_ts: datetime, end_ts: datetime, output_path: str) -> bool:
        with open(output_path, "wb") as f:
            f.write(b"SIMULATED_CLIP_DATA")
        logger.info(f"SimulatedNVR: created stub clip at {output_path}")
        return True


def get_nvr_adapter() -> NVRAdapter:
    t = settings.NVR_TYPE.lower()
    if t == "hikvision": return HikvisionAdapter()
    if t == "dahua":     return DahuaAdapter()
    if t == "simulated": return SimulatedNVRAdapter()
    return RTSPAdapter()
