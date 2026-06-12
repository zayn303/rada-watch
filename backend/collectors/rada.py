import asyncio
import logging
import httpx
from backend.config import settings

logger = logging.getLogger(__name__)

_BACKOFF = [1, 2, 4]


class RadaCollector:
    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, *_):
        if self._client:
            await self._client.aclose()

    async def _get(self, url: str, params: dict | None = None) -> dict | list | None:
        for attempt, delay in enumerate(_BACKOFF, 1):
            try:
                resp = await self._client.get(url, params=params)
                if resp.status_code == 200:
                    await asyncio.sleep(settings.RATE_LIMIT_DELAY)
                    return resp.json()
                logger.warning("GET %s → %s (attempt %d)", url, resp.status_code, attempt)
            except httpx.RequestError as e:
                logger.warning("GET %s error: %s (attempt %d)", url, e, attempt)
            if attempt < len(_BACKOFF):
                await asyncio.sleep(delay)
        return None

    async def get_mps(self) -> list[dict]:
        url = f"{settings.RADA_API_BASE}/mps/list.json"
        data = await self._get(url)
        if data is None:
            logger.warning("get_mps: no data from %s", url)
            return []
        if isinstance(data, list):
            return data
        return data.get("data", data.get("items", []))

    async def get_bills(self, page: int = 1) -> list[dict]:
        url = f"{settings.RADA_API_BASE}/laws/list.json"
        data = await self._get(url, params={"page": page})
        if data is None:
            logger.warning("get_bills: no data from %s page=%s", url, page)
            return []
        if isinstance(data, list):
            return data
        return data.get("data", data.get("items", []))

    async def get_votes(self, date_from: str, date_to: str, page: int = 1) -> list[dict]:
        url = f"{settings.IPORTAL_API_BASE}/vote/votes"
        params = {"date_from": date_from, "date_to": date_to, "page": page, "per_page": 50}
        data = await self._get(url, params=params)
        if data is None:
            logger.warning("get_votes: no data from %s", url)
            return []
        if isinstance(data, list):
            return data
        return data.get("data", data.get("items", data.get("votes", [])))
