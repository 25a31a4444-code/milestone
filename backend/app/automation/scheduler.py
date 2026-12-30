from __future__ import annotations

import logging
from typing import Any, Dict, List

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.automation.jobs import (
    run_deadline_monitor,
    run_opportunity_alerts,
    run_opportunity_feed_sync,
    run_weekly_progress_reports,
)
from app.core.config import get_settings

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def _scheduled_hackathon_sync() -> None:
    from app.db.session import SessionLocal
    from app.services.hackathon_lifecycle import sync_all_hackathon_statuses

    db = SessionLocal()
    try:
        sync_all_hackathon_statuses(db, trigger="scheduled")
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.SCHEDULER_ENABLED:
        logger.info("APScheduler disabled by configuration.")
        return
    if _scheduler and _scheduler.running:
        return

    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        run_deadline_monitor,
        "interval",
        minutes=max(10, settings.DEADLINE_SCAN_MINUTES),
        id="deadline_monitor",
        replace_existing=True,
    )
    _scheduler.add_job(
        run_opportunity_alerts,
        "interval",
        hours=6,
        id="opportunity_alerts",
        replace_existing=True,
    )
    _scheduler.add_job(
        run_weekly_progress_reports,
        "cron",
        day_of_week=settings.WEEKLY_REPORT_DAY,
        hour=settings.WEEKLY_REPORT_HOUR,
        id="weekly_progress_report",
        replace_existing=True,
    )
    _scheduler.add_job(
        run_opportunity_feed_sync,
        "interval",
        hours=max(1, settings.OPPORTUNITY_SYNC_HOURS),
        id="opportunity_feed_sync",
        replace_existing=True,
    )
    _scheduler.add_job(
        _scheduled_hackathon_sync,
        "interval",
        minutes=30,
        id="hackathon_lifecycle_sync",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("APScheduler started with %d jobs.", len(_scheduler.get_jobs()))


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None


def get_scheduler_status() -> Dict[str, Any]:
    running = bool(_scheduler and _scheduler.running)
    jobs: List[Dict[str, Any]] = []
    if _scheduler and running:
        for job in _scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger),
            })
    return {"running": running, "jobs": jobs}
