from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class CollectedPost:
    external_id: str
    content: str
    source_type: str
    source_url: str
    media_urls: Optional[list[str]] = None


class BaseCollector(ABC):
    @abstractmethod
    async def fetch_new_posts(self, last_fetched=None) -> list[CollectedPost]:
        pass

    @abstractmethod
    async def start(self):
        pass
