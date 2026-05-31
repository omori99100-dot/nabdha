import asyncio
import hashlib
from datetime import datetime
from typing import Optional

import httpx
from bs4 import BeautifulSoup
import structlog

from app.collectors.base import BaseCollector, CollectedPost

logger = structlog.get_logger()


class FacebookCollector(BaseCollector):
    def __init__(self, page_urls: list[str], proxy: Optional[str] = None):
        self.page_urls = page_urls
        self.proxy = proxy
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "ar,en;q=0.9",
        }

    async def fetch_new_posts(self, last_fetched: Optional[datetime] = None) -> list[CollectedPost]:
        posts = []
        async with httpx.AsyncClient(
            headers=self.headers,
            proxy=self.proxy,
            timeout=30.0,
            follow_redirects=True,
        ) as client:
            for page_url in self.page_urls:
                try:
                    page_posts = await self._scrape_page(client, page_url)
                    posts.extend(page_posts)
                    await asyncio.sleep(2)
                except Exception as e:
                    logger.error("facebook_scrape_error", page=page_url, error=str(e))
        return posts

    async def _scrape_page(self, client: httpx.AsyncClient, page_url: str) -> list[CollectedPost]:
        posts = []
        url = page_url.rstrip("/") + "/posts/"
        resp = await client.get(url)
        if resp.status_code != 200:
            logger.warning("facebook_page_fetch_failed", url=url, status=resp.status_code)
            return posts

        soup = BeautifulSoup(resp.text, "lxml")
        post_divs = soup.find_all("div", {"data-testid": "post_message"})

        for div in post_divs[:20]:
            text = div.get_text(strip=True)
            if not text or len(text) < 10:
                continue
            post_id = hashlib.md5(text.encode()).hexdigest()
            media_urls = []
            for img in div.find_all("img"):
                src = img.get("src")
                if src and "emoji" not in src:
                    media_urls.append(src)

            posts.append(
                CollectedPost(
                    external_id=f"fb_{post_id}",
                    content=text,
                    source_type="facebook_page",
                    source_url=page_url,
                    media_urls=media_urls if media_urls else None,
                )
            )
        return posts

    async def start(self):
        logger.info("facebook_collector_started", pages=len(self.page_urls))
        while True:
            posts = await self.fetch_new_posts()
            logger.info("facebook_collector_batch", count=len(posts))
            yield posts
            await asyncio.sleep(300)
