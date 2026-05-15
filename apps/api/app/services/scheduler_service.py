from __future__ import annotations

import logging
import os

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session

from app.db.session import engine
from app.services.recommendation_service import build_hybrid_microcycle, build_recommendation
from app.services.sync_service import run_garmin_sync

logger = logging.getLogger(__name__)

SCHEDULER_TIMEZONE = os.getenv('SCHEDULER_TIMEZONE', 'Europe/Madrid')
DAILY_COACH_REFRESH_HOUR = int(os.getenv('DAILY_COACH_REFRESH_HOUR', '4'))
DAILY_COACH_REFRESH_MINUTE = int(os.getenv('DAILY_COACH_REFRESH_MINUTE', '30'))

scheduler = BackgroundScheduler(timezone=SCHEDULER_TIMEZONE)


def _scheduled_sync_job() -> None:
    logger.info('Running scheduled Garmin sync job')
    with Session(engine) as session:
        run_garmin_sync(session)


def _scheduled_daily_coach_job() -> None:
    logger.info('Running scheduled daily coaching refresh job')
    with Session(engine) as session:
        # Persist fresh day-level recommendation and microcycle context daily.
        build_recommendation(session, user_id='default-user')
        build_hybrid_microcycle(session, user_id='default-user')


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(_scheduled_sync_job, 'interval', hours=6, id='garmin_sync', replace_existing=True)
    scheduler.add_job(
        _scheduled_daily_coach_job,
        'cron',
        hour=DAILY_COACH_REFRESH_HOUR,
        minute=DAILY_COACH_REFRESH_MINUTE,
        id='daily_coach_refresh',
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
