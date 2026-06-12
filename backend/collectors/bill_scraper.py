import asyncio
import logging
import httpx
from bs4 import BeautifulSoup
from backend.config import settings

logger = logging.getLogger(__name__)

_BACKOFF = [1, 2, 4]
_TEXT_SIZE_LIMIT = 51200  # 50KB


class BillScraper:
    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "TheyWork4You/1.0 civic-tech-ua"},
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *_):
        if self._client:
            await self._client.aclose()

    async def scrape_text(self, bill_id: str) -> tuple[str | None, str]:
        url = f"https://zakon.rada.gov.ua/laws/show/{bill_id}"

        for attempt, delay in enumerate(_BACKOFF, 1):
            try:
                resp = await self._client.get(url)

                if resp.status_code == 403:
                    logger.info("Bill %s: not published (403)", bill_id)
                    return None, url

                if resp.status_code != 200:
                    logger.warning("Bill %s: HTTP %s (attempt %d)", bill_id, resp.status_code, attempt)
                    if attempt < len(_BACKOFF):
                        await asyncio.sleep(delay)
                    continue

                body = resp.text.strip()
                if not body:
                    logger.info("Bill %s: empty body — not published", bill_id)
                    return None, url

                soup = BeautifulSoup(body, "html.parser")
                text = soup.get_text(separator="\n", strip=True)

                if len(text.encode("utf-8")) > _TEXT_SIZE_LIMIT:
                    logger.warning("Bill %s: text >50KB, storing URL only", bill_id)
                    return None, url

                await asyncio.sleep(settings.RATE_LIMIT_DELAY)
                return text, url

            except httpx.RequestError as e:
                logger.warning("Bill %s: request error %s (attempt %d)", bill_id, e, attempt)
                if attempt < len(_BACKOFF):
                    await asyncio.sleep(delay)

        return None, url
