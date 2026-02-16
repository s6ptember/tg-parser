import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from iphone_monitor.config.settings import settings
from iphone_monitor.parsers.base import BaseParser
from iphone_monitor.utils.logger import logger


@dataclass
class AdDetail:
    slug: str
    title: str
    price: int | None = None
    description: str | None = None
    seller_telegram: str | None = None
    source_group: str | None = None
    published_at: str | None = None
    images: list[str] = field(default_factory=list)


class DetailParser(BaseParser):
    async def parse(self, slug: str) -> AdDetail | None:
        url = f"{settings.base_url}/tbilisi/ad/{slug}"
        logger.info(f"Parsing detail page: {url}")

        try:
            html = await self.http_client.fetch(url)
        except Exception as e:
            logger.error(f"Failed to fetch detail page for {slug}: {e}")
            return None

        return self._extract_detail(html, slug)

    def _extract_detail(self, html: str, slug: str) -> AdDetail:
        soup = BeautifulSoup(html, "lxml")

        title = ""
        h1 = soup.select_one("h1")
        if h1:
            title = h1.get_text(strip=True)

        price = self._extract_price(soup)
        description = self._extract_description(soup)
        seller_telegram = self._extract_telegram_link(soup)
        source_group = self._extract_source_group(soup)
        published_at = self._extract_published_at(soup)
        images = self._extract_images(soup)

        return AdDetail(
            slug=slug,
            title=title,
            price=price,
            description=description,
            seller_telegram=seller_telegram,
            source_group=source_group,
            published_at=published_at,
            images=images,
        )

    def _extract_price(self, soup: BeautifulSoup) -> int | None:
        text = soup.get_text()
        price_match = re.search(r"([\d\s]+)\s*GEL", text)
        if price_match:
            price_str = price_match.group(1).replace(" ", "").strip()
            try:
                return int(price_str)
            except ValueError:
                return None
        return None

    def _extract_description(self, soup: BeautifulSoup) -> str | None:
        # Look for description blocks — common patterns on ad sites
        for selector in ["div.description", "div.ad-description", "article", "div.content"]:
            el = soup.select_one(selector)
            if el:
                return el.get_text(strip=True)

        # Fallback: look for the longest text block in the page
        paragraphs = soup.find_all("p")
        if paragraphs:
            longest = max(paragraphs, key=lambda p: len(p.get_text()))
            text = longest.get_text(strip=True)
            if len(text) > 20:
                return text

        return None

    def _extract_telegram_link(self, soup: BeautifulSoup) -> str | None:
        links = soup.find_all("a", href=re.compile(r"https?://t\.me/"))
        for link in links:
            href = link.get("href", "")
            match = re.search(r"https?://t\.me/(\w+)", href)
            if match:
                return f"@{match.group(1)}"
        return None

    def _extract_source_group(self, soup: BeautifulSoup) -> str | None:
        text = soup.get_text()
        match = re.search(r"@(\w+)", text)
        if match:
            return f"@{match.group(1)}"
        return None

    def _extract_published_at(self, soup: BeautifulSoup) -> str | None:
        time_el = soup.select_one("time")
        if time_el:
            return time_el.get("datetime") or time_el.get_text(strip=True)

        text = soup.get_text()
        date_match = re.search(r"\d{2}\.\d{2}\.\d{2}\s+\d{2}:\d{2}", text)
        if date_match:
            return date_match.group(0)
        return None

    def _extract_images(self, soup: BeautifulSoup) -> list[str]:
        images = []
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if "tovgram" in src and "ads" in src:
                images.append(src)
        return images
