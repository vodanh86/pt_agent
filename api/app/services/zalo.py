import httpx
from app.config import settings


async def send_zalo_message(thread_id: str, message: str, is_group: bool = True) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{settings.zalo_gateway_url}/send",
            json={"thread_id": thread_id, "message": message, "is_group": is_group},
            headers={"x-gateway-secret": settings.gateway_secret},
        )
        resp.raise_for_status()
        return resp.json()


async def gateway_health() -> bool:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{settings.zalo_gateway_url}/health",
                headers={"x-gateway-secret": settings.gateway_secret},
            )
            return resp.json().get("connected", False)
    except Exception:
        return False
