import re
from dataclasses import dataclass

from bs4 import BeautifulSoup

from iphone_monitor.config.settings import settings
from iphone_monitor.parsers.base import BaseParser
from iphone_monitor.utils.logger import logger


@dataclass
class AdPreview:
    slug: str
    title: str
    price: int | None
    image_url: str | None
    published_text: str | None


class ListingParser(BaseParser):
    async def parse_page(self, page: int = 1) -> list[AdPreview]:
        url = f"{settings.base_url}/tbilisi/category/iphone"
        if page > 1:
            url += f"?page={page}"

        logger.info(f"Parsing listing page {page}: {url}")
        html = await self.http_client.fetch(url)
        return self._extract_ads(html)

    def _extract_ads(self, html: str) -> list[AdPreview]:
        soup = BeautifulSoup(html, "lxml")
        ads = []

        cards = soup.select('a[href*="/tbilisi/ad/"]')
        for card in cards:
            try:
                ad = self._parse_card(card)
                if ad:
                    ads.append(ad)
            except Exception as e:
                logger.warning(f"Failed to parse card: {e}")

        logger.info(f"Extracted {len(ads)} ads from page")
        return ads

    def _parse_card(self, card) -> AdPreview | None:
        href = card.get("href", "")
        slug_match = re.search(r"/tbilisi/ad/(.+?)(?:\?|$)", href)
        if not slug_match:
            return None
        slug = slug_match.group(1).rstrip("/")

        title_el = card.select_one("h3")
        if not title_el:
            title_el = card.select_one("h2")
        title = title_el.get_text(strip=True) if title_el else ""
        if not title:
            return None

        price = self._extract_price(card)

        img = card.select_one("img")
        image_url = img.get("src") if img else None

        time_el = card.select_one("time")
        published_text = time_el.get_text(strip=True) if time_el else None

        return AdPreview(
            slug=slug,
            title=title,
            price=price,
            image_url=image_url,
            published_text=published_text,
        )

    def _extract_price(self, card) -> int | None:
        text = card.get_text()
        price_match = re.search(r"([\d\s]+)\s*GEL", text)
        if price_match:
            price_str = price_match.group(1).replace(" ", "").strip()
            try:
                return int(price_str)
            except ValueError:
                return None
        return None
