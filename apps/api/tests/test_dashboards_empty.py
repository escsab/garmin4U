from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from sqlmodel import Session, SQLModel, create_engine

from app.models.entities import DailyHealth, SleepSummary, SyncState, TrainingReadiness
from app.services.dashboard_service import (
    get_correlations,
    get_health_dashboard,
    get_home_overview,
    get_performance_dashboard,
    get_running_dashboard,
    get_strength_dashboard,
    get_today_dashboard,
    get_timeline,
)


def test_dashboard_services_handle_empty_database() -> None:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        home = get_home_overview(session)
        health = get_health_dashboard(session)
        performance = get_performance_dashboard(session)
        running = get_running_dashboard(session)
        strength = get_strength_dashboard(session)
        correlations = get_correlations(session)
        timeline = get_timeline(session)

    assert isinstance(home.kpis, list)
    assert isinstance(health.metrics, dict)
    assert performance.weekly_load == []
    assert running.weekly_distance_km == []
    assert strength.key_exercises == []
    assert len(correlations.charts) >= 1
    assert all(len(chart.points) == 0 for chart in correlations.charts)
    assert timeline.events == []


def test_today_dashboard_explains_sync_ok_without_today_data() -> None:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            SyncState(
                user_id='default-user',
                stream='daily_health',
                last_synced_at=datetime.now(UTC),
                last_status='ok',
            )
        )
        session.commit()
        today = get_today_dashboard(session)

    assert today.has_today_data is False
    assert today.last_sync_status == 'ok'
    assert 'Sincronización correcta' in today.key_message


def test_today_dashboard_falls_back_to_latest_complete_historical_day() -> None:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    fallback_day = date.today() - timedelta(days=45)

    with Session(engine) as session:
        session.add(
            SyncState(
                user_id='default-user',
                stream='daily_health',
                last_synced_at=datetime.now(UTC),
                last_status='ok',
            )
        )
        session.add(
            DailyHealth(
                user_id='default-user',
                date=fallback_day,
                resting_hr=52,
                hrv=63.0,
                stress_avg=21.0,
                body_battery_high=74,
                steps=9800,
            )
        )
        session.add(
            SleepSummary(
                user_id='default-user',
                date=fallback_day,
                sleep_duration_min=446.0,
            )
        )
        session.add(
            TrainingReadiness(
                user_id='default-user',
                date=fallback_day,
                readiness_score=78,
            )
        )
        session.commit()

        today = get_today_dashboard(session)

    assert today.has_today_data is False
    assert today.is_fallback is True
    assert today.fallback_reason == 'latest_complete_day'
    assert today.display_date == fallback_day
    assert today.data_completeness_pct > 0
