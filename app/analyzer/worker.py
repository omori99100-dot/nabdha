import asyncio
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.analyzer.mimo import MimoAnalyzer
from app.models.post import RawPost
from app.models.analysis import AnalysisResult
from app.core.config import get_settings
import structlog

logger = structlog.get_logger()
settings = get_settings()


class AnalyzerWorker:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.analyzer = MimoAnalyzer()

    async def get_unprocessed_posts(self, limit: int = None) -> list[dict]:
        limit = limit or settings.ANALYSIS_BATCH_SIZE
        result = await self.db.execute(
            select(RawPost.id, RawPost.content)
            .where(RawPost.processed == False)
            .limit(limit)
        )
        rows = result.all()
        return [{"id": row.id, "content": row.content} for row in rows]

    async def store_results(self, results: list[dict]) -> int:
        stored = 0
        for r in results:
            raw_post_id = r.pop("raw_post_id", None)
            if not raw_post_id:
                continue

            record = AnalysisResult(
                raw_post_id=raw_post_id,
                extracted_json=r,
                confidence=0.9 if r.get("is_opportunity") is not None else 0.5,
            )
            self.db.add(record)

            await self.db.execute(
                update(RawPost).where(RawPost.id == raw_post_id).values(processed=True)
            )
            stored += 1

        await self.db.commit()
        return stored

    async def run_batch(self) -> int:
        posts = await self.get_unprocessed_posts()
        if not posts:
            return 0

        logger.info("analyzer_batch_start", count=len(posts))
        results = await self.analyzer.batch_analyze(posts)
        stored = await self.store_results(results)
        logger.info("analyzer_batch_done", analyzed=len(results), stored=stored)
        return stored
