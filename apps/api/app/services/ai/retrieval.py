from __future__ import annotations

from datetime import date, datetime, time, timedelta
from statistics import mean

from sqlmodel import Session, select

from app.models.entities import (
    Activity,
    CoachMemory,
    DailyHealth,
    DerivedMetric,
    SleepSummary,
    StrengthSession,
    StrengthSet,
    TrainingReadiness,
    UserProfile,
)


def _sum_metric(session: Session, user_id: str, key: str, start: date, end: date) -> float:
    rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == key,
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= start,
            DerivedMetric.date <= end,
        )
    ).all()
    return sum(row.metric_value for row in rows)


def _avg_health_field(session: Session, user_id: str, field_name: str, start: date, end: date) -> float | None:
    rows = session.exec(
        select(DailyHealth).where(
            DailyHealth.user_id == user_id,
            DailyHealth.date >= start,
            DailyHealth.date <= end,
        )
    ).all()
    values: list[float] = []
    for row in rows:
        value = getattr(row, field_name)
        if value is not None:
            values.append(float(value))
    if not values:
        return None
    return mean(values)


def _avg_sleep(session: Session, user_id: str, start: date, end: date) -> float | None:
    rows = session.exec(
        select(SleepSummary).where(
            SleepSummary.user_id == user_id,
            SleepSummary.date >= start,
            SleepSummary.date <= end,
        )
    ).all()
    values = [row.sleep_duration_min for row in rows if row.sleep_duration_min is not None]
    if not values:
        return None
    return mean(values)


def _latest_readiness(session: Session, user_id: str) -> int | None:
    row = session.exec(
        select(TrainingReadiness)
        .where(TrainingReadiness.user_id == user_id)
        .order_by(TrainingReadiness.date.desc())
        .limit(1)
    ).first()
    return row.readiness_score if row else None


def _recent_running_stats(session: Session, user_id: str, start: date, end: date) -> dict:
    start_dt = datetime.combine(start, time.min)
    end_dt_exclusive = datetime.combine(end + timedelta(days=1), time.min)

    runs = session.exec(
        select(Activity).where(
            Activity.user_id == user_id,
            Activity.activity_type == 'running',
            Activity.start_time >= start_dt,
            Activity.start_time < end_dt_exclusive,
        )
    ).all()

    total_distance = sum((run.distance_m or 0) / 1000 for run in runs)
    total_minutes = sum((run.duration_sec or 0) / 60 for run in runs)
    avg_pace = None
    if total_distance > 0:
        avg_pace = total_minutes / total_distance

    return {
        'run_sessions': len(runs),
        'run_distance_km': round(total_distance, 2),
        'avg_pace_min_per_km': round(avg_pace, 2) if avg_pace else None,
    }


def _recent_strength_stats(session: Session, user_id: str, start: date, end: date) -> dict:
    sessions = session.exec(
        select(StrengthSession).where(
            StrengthSession.user_id == user_id,
            StrengthSession.session_date >= start,
            StrengthSession.session_date <= end,
        )
    ).all()

    rows = session.exec(
        select(StrengthSession, StrengthSet)
        .join(StrengthSet, StrengthSet.session_id == StrengthSession.id)
        .where(
            StrengthSession.user_id == user_id,
            StrengthSession.session_date >= start,
            StrengthSession.session_date <= end,
        )
    ).all()

    total_volume = 0.0
    exercise_counts: dict[str, int] = {}
    for sess, set_row in rows:
        exercise = (set_row.exercise or '').strip().lower()
        if exercise:
            exercise_counts[exercise] = exercise_counts.get(exercise, 0) + 1

        effective_load = set_row.load_kg or 0
        if set_row.is_assisted and set_row.assistance_kg:
            effective_load = max(0.0, effective_load - set_row.assistance_kg)
        total_volume += effective_load * float(set_row.reps or 0)

    top_exercises = sorted(exercise_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        'strength_sessions': len(sessions),
        'strength_volume_kg': round(total_volume, 2),
        'top_exercises': top_exercises,
    }


def build_retrieval_context(session: Session, user_id: str, message: str) -> dict:
    today = date.today()
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)

    user = session.get(UserProfile, user_id)
    memories = session.exec(
        select(CoachMemory)
        .where(CoachMemory.user_id == user_id)
        .order_by(CoachMemory.updated_at.desc())
        .limit(20)
    ).all()

    running_7d = _recent_running_stats(session, user_id, last_7_start, today)
    running_30d = _recent_running_stats(session, user_id, last_30_start, today)
    strength_7d = _recent_strength_stats(session, user_id, last_7_start, today)
    strength_30d = _recent_strength_stats(session, user_id, last_30_start, today)

    sleep_7d = _avg_sleep(session, user_id, last_7_start, today)
    sleep_30d = _avg_sleep(session, user_id, last_30_start, today)
    rhr_7d = _avg_health_field(session, user_id, 'resting_hr', last_7_start, today)
    rhr_30d = _avg_health_field(session, user_id, 'resting_hr', last_30_start, today)
    hrv_7d = _avg_health_field(session, user_id, 'hrv', last_7_start, today)

    acute_7d = _sum_metric(session, user_id, 'total_load', last_7_start, today)
    acute_chronic = session.exec(
        select(DerivedMetric)
        .where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'acute_chronic_ratio',
            DerivedMetric.window == 'rolling',
            DerivedMetric.date == today,
        )
        .limit(1)
    ).first()

    context = {
        'question': message,
        'date': today.isoformat(),
        'profile': {
            'display_name': user.display_name if user else 'Athlete',
            'sex': user.sex if user else 'male',
            'goals': user.goals if user else {},
            'preferences': user.coaching_preferences if user else {},
        },
        'memory': [
            {
                'type': m.memory_type,
                'key': m.memory_key,
                'value': m.value,
                'confidence': m.confidence,
            }
            for m in memories
        ],
        'window_7d': {
            'running': running_7d,
            'strength': strength_7d,
            'sleep_avg_min': round(sleep_7d, 1) if sleep_7d is not None else None,
            'resting_hr_avg': round(rhr_7d, 1) if rhr_7d is not None else None,
            'hrv_avg': round(hrv_7d, 1) if hrv_7d is not None else None,
            'total_load': round(acute_7d, 1),
        },
        'window_30d': {
            'running': running_30d,
            'strength': strength_30d,
            'sleep_avg_min': round(sleep_30d, 1) if sleep_30d is not None else None,
            'resting_hr_avg': round(rhr_30d, 1) if rhr_30d is not None else None,
        },
        'readiness': {
            'latest_score': _latest_readiness(session, user_id),
            'acute_chronic_ratio': round(acute_chronic.metric_value, 2) if acute_chronic else None,
        },
    }

    return context
