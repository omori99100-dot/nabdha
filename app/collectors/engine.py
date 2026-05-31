import asyncio
from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.base import CollectedPost
from app.collectors.facebook import FacebookCollector
from app.collectors.telegram import TelegramCollector
from app.models.source import Source
from app.models.post import RawPost
from app.core.config import get_settings
import structlog

logger = structlog.get_logger()
settings = get_settings()


class CollectorEngine:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.collectors = []

    async def load_collectors(self):
        result = await self.db.execute(select(Source).where(Source.enabled == True))
        sources = result.scalars().all()

        fb_pages = [s.url_or_id for s in sources if s.type == "facebook_page"]
        tg_channels = [s.url_or_id for s in sources if s.type == "telegram_channel"]

        if fb_pages:
            self.collectors.append(FacebookCollector(fb_pages))
        if tg_channels:
            self.collectors.append(TelegramCollector(tg_channels))

        logger.info("collectors_loaded", facebook=len(fb_pages), telegram=len(tg_channels))

    async def store_posts(self, posts: list[CollectedPost]) -> int:
        new_count = 0
        for post in posts:
            existing = await self.db.execute(
                select(RawPost).where(RawPost.external_id == post.external_id)
            )
            if existing.scalar_one_or_none():
                continue

            raw = RawPost(
                source_id=0,
                external_id=post.external_id,
                content=post.content,
                media_urls=post.media_urls,
            )
            self.db.add(raw)
            new_count += 1

        await self.db.commit()
        return new_count

    async def run_cycle(self) -> int:
        total_new = 0
        for collector in self.collectors:
            try:
                posts = await collector.fetch_new_posts()
                new = await self.store_posts(posts)
                total_new += new
                logger.info("collector_cycle", collector=type(collector).__name__, new_posts=new)
            except Exception as e:
                logger.error("collector_cycle_error", collector=type(collector).__name__, error=str(e))
        return total_new
