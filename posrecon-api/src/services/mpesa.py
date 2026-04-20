import base64, httpx, logging
from datetime import datetime
from src.config import settings

logger = logging.getLogger("posrecon.mpesa")


async def get_access_token() -> str:
    creds = base64.b64encode(
        f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}".encode()
    ).decode()
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{settings.MPESA_BASE_URL}/oauth/v1/generate?grant_type=client_credentials",
            headers={"Authorization": f"Basic {creds}"},
        )
        r.raise_for_status()
        return r.json()["access_token"]


async def verify_stk_transaction(checkout_request_id: str) -> dict:
    """Query M-Pesa for STK push result."""
    if not settings.MPESA_CONSUMER_KEY:
        return {"ResultCode": "0", "ResultDesc": "Simulated success", "simulated": True}
    try:
        token = await get_access_token()
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                f"{settings.MPESA_BASE_URL}/mpesa/stkpushquery/v1/query",
                headers={"Authorization": f"Bearer {token}"},
                json={"BusinessShortCode": settings.MPESA_SHORTCODE,
                      "Password": _stk_password(),
                      "Timestamp": datetime.now().strftime("%Y%m%d%H%M%S"),
                      "CheckoutRequestID": checkout_request_id},
            )
            r.raise_for_status()
            return r.json()
    except Exception as e:
        logger.error(f"M-Pesa verify error: {e}")
        return {"error": str(e)}


def _stk_password() -> str:
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    raw = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{ts}"
    return base64.b64encode(raw.encode()).decode()
