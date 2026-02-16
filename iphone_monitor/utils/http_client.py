import asyncio
import random
import ssl

import aiohttp
import certifi

from iphone_monitor.config.settings import settings
from iphone_monitor.utils.logger import logger

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]

RETRY_DELAYS = [1, 2, 4]


class HttpClient:
    def __init__(self):
        self._session: aiohttp.ClientSession | None = None
        self._last_request_time: float = 0

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            ssl_ctx = ssl.create_default_context(cafile=certifi.where())
            connector = aiohttp.TCPConnector(ssl=ssl_ctx)
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self._session

    async def _rate_limit(self):
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < settings.request_delay_seconds:
            await asyncio.sleep(settings.request_delay_seconds - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()

    async def fetch(self, url: str) -> str:
        session = await self._get_session()

        for attempt in range(settings.max_retries):
            try:
                await self._rate_limit()
                headers = {"User-Agent": random.choice(USER_AGENTS)}
                async with session.get(url, headers=headers) as response:
                    if response.status == 429:
                        delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                        logger.warning(f"Rate limited (429), retrying in {delay}s: {url}")
                        await asyncio.sleep(delay)
                        continue
                    response.raise_for_status()
                    return await response.text()
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                logger.warning(
                    f"Request failed (attempt {attempt + 1}/{settings.max_retries}): {e}. "
                    f"Retrying in {delay}s"
                )
                if attempt < settings.max_retries - 1:
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"All retries exhausted for {url}")
                    raise

        raise aiohttp.ClientError(f"Failed to fetch {url} after {settings.max_retries} attempts")

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
