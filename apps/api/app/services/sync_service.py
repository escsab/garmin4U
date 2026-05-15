from __future__ import annotations

import hashlib
import json
import logging
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from app.core.config import get_settings
from app.models.entities import (
    Activity,
    DailyHealth,
    RawGarminPayload,
    SleepSummary,
    SyncState,
    TimelineEvent,
    TrainingReadiness,
    UserProfile,
)
from app.schemas.domain import SyncResponse
from app.services.connectors.base import GarminSyncBundle
from app.services.connectors.garmin_connect import GarminConnectConnector
from app.services.connectors.mock_garmin import MockGarminConnector
from app.services.derived_metrics_service import recalculate_metrics
from app.services.insight_service import generate_recent_insights

logger = logging.getLogger(__name__)


def _get_connector():
    settings = get_settings()
    if settings.garmin_connector == 'garmin_connect':
        return GarminConnectConnector()
    return MockGarminConnector()


def _ensure_user(session: Session, user_id: str) -> None:
    user = session.get(UserProfile, user_id)
    if not user:
        session.add(
            UserProfile(
                id=user_id,
                display_name='Hybrid Athlete',
                goals={
                    'primary': ['improve_running_endurance', 'improve_strength'],
                    'constraints': ['early_morning_training', 'fatigue_management'],
                },
                coaching_preferences={
                    'style': 'direct_evidence_based',
                    'risk_tolerance': 'moderate',
                },
            )
        )
        session.commit()


def _record_raw_payload(
    session: Session,
    *,
    user_id: str,
    stream: str,
    external_id: str,
    payload: dict,
    recorded_at: datetime | None,
) -> None:
    payload_json = json.dumps(payload, sort_keys=True)
    payload_hash = hashlib.sha256(payload_json.encode('utf-8')).hexdigest()

    existing = session.exec(
        select(RawGarminPayload).where(
            RawGarminPayload.user_id == user_id,
            RawGarminPayload.stream == stream,
            RawGarminPayload.external_id == external_id,
            RawGarminPayload.payload_hash == payload_hash,
        )
    ).first()
    if existing:
        return

    session.add(
        RawGarminPayload(
            user_id=user_id,
            stream=stream,
            external_id=external_id,
            payload_hash=payload_hash,
            payload=payload,
            recorded_at=recorded_at,
        )
    )


def _upsert_sync_state(session: Session, user_id: str, stream: str, status: str, error: str | None = None) -> None:
    row = session.exec(
        select(SyncState).where(SyncState.user_id == user_id, SyncState.stream == stream)
    ).first()
    now = datetime.utcnow()
    if row:
        row.last_synced_at = now
        row.last_status = status
        row.last_error = error
    else:
        session.add(
            SyncState(
                user_id=user_id,
                stream=stream,
                last_synced_at=now,
                last_status=status,
                last_error=error,
            )
        )


def _upsert_activity(session: Session, user_id: str, activity_payload) -> bool:
    existing = session.exec(
        select(Activity).where(
            Activity.user_id == user_id,
            Activity.source == 'garmin',
            Activity.external_id == activity_payload.external_id,
        )
    ).first()

    started = datetime.fromisoformat(activity_payload.start_time)

    if existing:
        existing.start_time = started
        existing.activity_type = activity_payload.activity_type
        existing.name = activity_payload.name
        existing.duration_sec = activity_payload.duration_sec
        existing.distance_m = activity_payload.distance_m
        existing.elevation_gain_m = activity_payload.elevation_gain_m
        existing.avg_hr = activity_payload.avg_hr
        existing.max_hr = activity_payload.max_hr
        existing.avg_speed_mps = activity_payload.avg_speed_mps
        existing.avg_cadence = activity_payload.avg_cadence
        existing.calories = activity_payload.calories
        existing.training_load = activity_payload.training_load
        existing.intensity_minutes = activity_payload.intensity_minutes
        existing.updated_at = datetime.utcnow()
        created = False
    else:
        session.add(
            Activity(
                user_id=user_id,
                source='garmin',
                external_id=activity_payload.external_id,
                start_time=started,
                activity_type=activity_payload.activity_type,
                name=activity_payload.name,
                duration_sec=activity_payload.duration_sec,
                distance_m=activity_payload.distance_m,
                elevation_gain_m=activity_payload.elevation_gain_m,
                avg_hr=activity_payload.avg_hr,
                max_hr=activity_payload.max_hr,
                avg_speed_mps=activity_payload.avg_speed_mps,
                avg_cadence=activity_payload.avg_cadence,
                calories=activity_payload.calories,
                training_load=activity_payload.training_load,
                intensity_minutes=activity_payload.intensity_minutes,
            )
        )
        created = True
    return created


def _upsert_daily_health(session: Session, user_id: str, payload) -> None:
    row = session.exec(
        select(DailyHealth).where(DailyHealth.user_id == user_id, DailyHealth.date == date.fromisoformat(payload.date))
    ).first()

    if row:
        row.resting_hr = payload.resting_hr
        row.hrv = payload.hrv
        row.stress_avg = payload.stress_avg
        row.body_battery_high = payload.body_battery_high
        row.body_battery_low = payload.body_battery_low
        row.steps = payload.steps
        row.calories = payload.calories
        row.weight_kg = payload.weight_kg
        row.body_fat_pct = payload.body_fat_pct
    else:
        session.add(
            DailyHealth(
                user_id=user_id,
                date=date.fromisoformat(payload.date),
                resting_hr=payload.resting_hr,
                hrv=payload.hrv,
                stress_avg=payload.stress_avg,
                body_battery_high=payload.body_battery_high,
                body_battery_low=payload.body_battery_low,
                steps=payload.steps,
                calories=payload.calories,
                weight_kg=payload.weight_kg,
                body_fat_pct=payload.body_fat_pct,
            )
        )


def _upsert_sleep(session: Session, user_id: str, payload) -> None:
    row = session.exec(
        select(SleepSummary).where(SleepSummary.user_id == user_id, SleepSummary.date == date.fromisoformat(payload.date))
    ).first()

    if row:
        row.sleep_duration_min = payload.sleep_duration_min
        row.sleep_score = payload.sleep_score
        row.deep_sleep_min = payload.deep_sleep_min
        row.rem_sleep_min = payload.rem_sleep_min
        row.awake_min = payload.awake_min
    else:
        session.add(
            SleepSummary(
                user_id=user_id,
                date=date.fromisoformat(payload.date),
                sleep_duration_min=payload.sleep_duration_min,
                sleep_score=payload.sleep_score,
                deep_sleep_min=payload.deep_sleep_min,
                rem_sleep_min=payload.rem_sleep_min,
                awake_min=payload.awake_min,
            )
        )


def _upsert_readiness(session: Session, user_id: str, payload) -> None:
    row = session.exec(
        select(TrainingReadiness).where(
            TrainingReadiness.user_id == user_id,
            TrainingReadiness.date == date.fromisoformat(payload.date),
        )
    ).first()

    if row:
        row.readiness_score = payload.readiness_score
        row.recovery_time_hours = payload.recovery_time_hours
        row.acute_load = payload.acute_load
    else:
        session.add(
            TrainingReadiness(
                user_id=user_id,
                date=date.fromisoformat(payload.date),
                readiness_score=payload.readiness_score,
                recovery_time_hours=payload.recovery_time_hours,
                acute_load=payload.acute_load,
            )
        )


def _append_timeline_sync_event(session: Session, user_id: str, start_date: date, end_date: date) -> None:
    session.add(
        TimelineEvent(
            user_id=user_id,
            event_time=datetime.utcnow(),
            event_type='sync',
            title='Sincronización Garmin completada',
            description=f'Se sincronizaron datos Garmin desde {start_date.isoformat()} hasta {end_date.isoformat()}.',
            source='system',
            tags=['sync', 'garmin'],
        )
    )


def _append_activity_timeline_event(session: Session, user_id: str, activity_payload) -> None:
    start_at = datetime.fromisoformat(activity_payload.start_time)
    tags = [activity_payload.activity_type, 'garmin-activity']
    distance_km = round((activity_payload.distance_m or 0) / 1000, 2)
    duration_min = round((activity_payload.duration_sec or 0) / 60, 1)
    session.add(
        TimelineEvent(
            user_id=user_id,
            event_time=start_at,
            event_type='activity',
            title=activity_payload.name,
            description=f'{activity_payload.activity_type} - {distance_km} km - {duration_min} min',
            source='garmin',
            tags=tags,
        )
    )


def _append_notable_health_event(session: Session, user_id: str, health_payload) -> None:
    event_date = date.fromisoformat(health_payload.date)
    signals: list[str] = []
    if health_payload.resting_hr is not None and health_payload.resting_hr >= 56:
        signals.append(f'resting_hr={health_payload.resting_hr}')
    if health_payload.stress_avg is not None and health_payload.stress_avg >= 38:
        signals.append(f'stress={round(float(health_payload.stress_avg), 1)}')
    if health_payload.body_battery_low is not None and health_payload.body_battery_low <= 14:
        signals.append(f'body_battery_low={health_payload.body_battery_low}')

    if not signals:
        return

    title = 'Señal de salud destacable'
    existing = session.exec(
        select(TimelineEvent).where(
            TimelineEvent.user_id == user_id,
            TimelineEvent.event_type == 'health',
            TimelineEvent.title == title,
            TimelineEvent.event_time >= datetime.combine(event_date, datetime.min.time()),
            TimelineEvent.event_time < datetime.combine(event_date + timedelta(days=1), datetime.min.time()),
        )
    ).first()
    if existing:
        return

    session.add(
        TimelineEvent(
            user_id=user_id,
            event_time=datetime.combine(event_date, datetime.min.time()),
            event_type='health',
            title=title,
            description=', '.join(signals),
            source='garmin',
            tags=['health', 'recovery'],
        )
    )


def run_garmin_sync(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> SyncResponse:
    settings = get_settings()
    today = date.today()
    if end_date is None:
        end_date = today
    if start_date is None:
        start_date = end_date - timedelta(days=settings.sync_default_lookback_days)

    _ensure_user(session, user_id)

    connector = _get_connector()
    streams_written = {
        'activities': 0,
        'daily_health': 0,
        'sleep': 0,
        'readiness': 0,
    }

    try:
        bundle: GarminSyncBundle = connector.fetch(start_date=start_date, end_date=end_date)

        new_activities = 0
        for record in bundle.activities:
            _record_raw_payload(
                session,
                user_id=user_id,
                stream='activities',
                external_id=record.external_id,
                payload=record.__dict__,
                recorded_at=datetime.fromisoformat(record.start_time),
            )
            created = _upsert_activity(session, user_id, record)
            if created:
                new_activities += 1
                _append_activity_timeline_event(session, user_id, record)
            streams_written['activities'] += 1

        for record in bundle.daily_health:
            _record_raw_payload(
                session,
                user_id=user_id,
                stream='daily_health',
                external_id=record.external_id,
                payload=record.__dict__,
                recorded_at=datetime.fromisoformat(record.date + 'T00:00:00'),
            )
            _upsert_daily_health(session, user_id, record)
            _append_notable_health_event(session, user_id, record)
            streams_written['daily_health'] += 1

        for record in bundle.sleep:
            _record_raw_payload(
                session,
                user_id=user_id,
                stream='sleep',
                external_id=record.external_id,
                payload=record.__dict__,
                recorded_at=datetime.fromisoformat(record.date + 'T00:00:00'),
            )
            _upsert_sleep(session, user_id, record)
            streams_written['sleep'] += 1

        for record in bundle.readiness:
            _record_raw_payload(
                session,
                user_id=user_id,
                stream='readiness',
                external_id=record.external_id,
                payload=record.__dict__,
                recorded_at=datetime.fromisoformat(record.date + 'T00:00:00'),
            )
            _upsert_readiness(session, user_id, record)
            streams_written['readiness'] += 1

        recalculate_metrics(session, user_id=user_id, start_date=start_date, end_date=end_date)
        generate_recent_insights(session, user_id=user_id, as_of=end_date)

        _upsert_sync_state(session, user_id, 'activities', 'ok')
        _upsert_sync_state(session, user_id, 'daily_health', 'ok')
        _upsert_sync_state(session, user_id, 'sleep', 'ok')
        _upsert_sync_state(session, user_id, 'readiness', 'ok')

        if new_activities > 0:
            _append_timeline_sync_event(session, user_id, start_date, end_date)

        session.commit()

        return SyncResponse(
            status='ok',
            streams=streams_written,
            message=f'Datos Garmin sincronizados para {start_date.isoformat()} a {end_date.isoformat()}.',
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception('Garmin sync failed')
        _upsert_sync_state(session, user_id, 'activities', 'error', str(exc))
        _upsert_sync_state(session, user_id, 'daily_health', 'error', str(exc))
        _upsert_sync_state(session, user_id, 'sleep', 'error', str(exc))
        _upsert_sync_state(session, user_id, 'readiness', 'error', str(exc))
        session.commit()

        return SyncResponse(
            status='error',
            streams=streams_written,
            message=f'La sincronización falló: {exc}',
        )
