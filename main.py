import asyncio

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.core.database import async_session
from app.collectors.engine import CollectorEngine
from app.analyzer.worker import AnalyzerWorker
from app.alerts.generator import AlertGenerator
from app.core.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


async def collector_job():
    async with async_session() as db:
        engine = CollectorEngine(db)
        await engine.load_collectors()
        new = await engine.run_cycle()
        logger.info("collector_job_done", new_posts=new)


async def analyzer_job():
    async with async_session() as db:
        worker = AnalyzerWorker(db)
        analyzed = await worker.run_batch()
        logger.info("analyzer_job_done", analyzed=analyzed)


async def alert_job():
    async with async_session() as db:
        generator = AlertGenerator(db)
        sent = await generator.run_cycle()
        logger.info("alert_job_done", sent=sent)


async def main():
    logger.info("nabdha_starting")
    scheduler = AsyncIOScheduler()
    scheduler.add_job(collector_job, "interval", seconds=settings.SCRAPE_INTERVAL, id="collector")
    scheduler.add_job(analyzer_job, "interval", seconds=30, id="analyzer")
    scheduler.add_job(alert_job, "interval", seconds=settings.ALERT_CHECK_INTERVAL, id="alerts")
    scheduler.start()
    logger.info("nabdha_scheduler_started")

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("nabdha_stopped")


if __name__ == "__main__":
    asyncio.run(main())
