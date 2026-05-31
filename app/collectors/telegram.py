import asyncio
from datetime import datetime
from typing import Optional

from telethon import TelegramClient
from telethon.tl.types import Message

from app.collectors.base import BaseCollector, CollectedPost
from app.core.config import get_settings
import structlog

logger = structlog.get_logger()
settings = get_settings()


class TelegramCollector(BaseCollector):
    def __init__(self, channel_usernames: list[str]):
        self.client = TelegramClient(
            "nabdha_session",
            api_id=0,
            api_hash="",
        )
        self.channel_usernames = channel_usernames

    async def start(self):
        await self.client.start()
        logger.info("telegram_collector_started", channels=len(self.channel_usernames))
        while True:
            posts = await self.fetch_new_posts()
            logger.info("telegram_collector_batch", count=len(posts))
            yield posts
            await asyncio.sleep(60)

    async def fetch_new_posts(self, last_fetched: Optional[datetime] = None) -> list[CollectedPost]:
        posts = []
        for channel in self.channel_usernames:
            try:
                async for message in self.client.iter_messages(channel, limit=20):
                    if not message.text or len(message.text) < 10:
                        continue
                    if last_fetched and message.date < last_fetched:
                        continue
                    post = CollectedPost(
                        external_id=f"tg_{channel}_{message.id}",
                        content=message.text,
                        source_type="telegram_channel",
                        source_url=f"https://t.me/{channel}",
                    )
                    posts.append(post)
            except Exception as e:
                logger.error("telegram_fetch_error", channel=channel, error=str(e))
        return posts
