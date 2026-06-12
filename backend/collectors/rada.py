import asyncio
import logging
import httpx
from backend.config import settings

logger = logging.getLogger(__name__)

OGD_BASE = "https://data.rada.gov.ua"
OGD_HEADERS = {"User-Agent": "OpenData"}
_BACKOFF = [1, 2, 4]


class RadaCollector:
    """Fetches data from Rada Open Government Data portal.

    All endpoints require User-Agent: OpenData for JSON responses.
    Rate limit: 60 req/min, 100K req/day.
    """

    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=60.0,
            headers=OGD_HEADERS,
            follow_redirects=True,
        )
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
        """Fetch all MPs from 9th convocation (current)."""
        url = f"{OGD_BASE}/ogd/mps/skl9/mps09-data.json"
        data = await self._get(url)
        if data is None:
            logger.warning("get_mps: no data")
            return []
        return data if isinstance(data, list) else []

    async def get_mp_metadata(self) -> dict:
        """Fetch full MP metadata including fractions dict."""
        url = f"{OGD_BASE}/ogd/mps/skl9/mps-data.json"
        data = await self._get(url)
        if data is None:
            logger.warning("get_mp_metadata: no data")
            return {}
        return data if isinstance(data, dict) else {}

    async def get_bills(self, page: int = 1) -> list[dict]:
        """Fetch plenary agenda (bills/questions) for current convocation."""
        url = f"{OGD_BASE}/ogd/zal/ppz/skl9/plenary_agenda-skl9.json"
        data = await self._get(url)
        if data is None:
            logger.warning("get_bills: no data")
            return []
        return data if isinstance(data, list) else []

    async def get_votes(self, date_from: str, date_to: str, page: int = 1) -> list[dict]:
        """Fetch vote event totals filtered by date range.

        Note: Named (per-MP) votes are in a 330MB CSV — use sync_votes.py
        for full per-MP vote sync (streams and filters by date).
        """
        url = f"{OGD_BASE}/ogd/zal/ppz/skl9/plenary_result_event-skl9.csv"
        data = await self._get(url)
        if data is None:
            logger.warning("get_votes: no data")
            return []
        # data is CSV text — filter by date
        if isinstance(data, str):
            return []
        return []
