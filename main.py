import asyncio
import signal

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from iphone_monitor.config.settings import settings
from iphone_monitor.database.repository import init_db
from iphone_monitor.scheduler.jobs import daily_full_parse, monitor_new_ads
from iphone_monitor.utils.logger import logger


async def main():
    logger.info("Starting iPhone Monitor")

    await init_db()

    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        daily_full_parse,
        trigger=CronTrigger(hour=settings.daily_parse_hour, minute=0),
        id="daily_full_parse",
        name="Daily full parse",
    )

    scheduler.add_job(
        monitor_new_ads,
        trigger=IntervalTrigger(minutes=settings.monitor_interval_minutes),
        id="monitor_new_ads",
        name="Monitor new ads",
    )

    scheduler.start()
    logger.info(
        f"Scheduler started: daily parse at {settings.daily_parse_hour:02d}:00, "
        f"monitoring every {settings.monitor_interval_minutes} min"
    )

    # Run initial full parse on first start
    logger.info("Running initial full parse...")
    await daily_full_parse()

    stop_event = asyncio.Event()

    def shutdown(sig):
        logger.info(f"Received signal {sig.name}, shutting down...")
        scheduler.shutdown(wait=False)
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown, sig)

    await stop_event.wait()
    logger.info("iPhone Monitor stopped")


if __name__ == "__main__":
    asyncio.run(main())
