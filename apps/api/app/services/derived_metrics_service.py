from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from statistics import mean, stdev

from sqlmodel import Session, select

from app.models.entities import Activity, DerivedMetric, StrengthSession, StrengthSet


def _daterange(start: date, end: date) -> list[date]:
    days: list[date] = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)
    return days


def _upsert_metric(
    session: Session,
    *,
    user_id: str,
    metric_date: date,
    key: str,
    value: float,
    unit: str,
    modality: str,
    window: str,
) -> None:
    existing = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.date == metric_date,
            DerivedMetric.metric_key == key,
            DerivedMetric.window == window,
        )
    ).first()

    if existing:
        existing.metric_value = value
        existing.metric_unit = unit
        existing.modality = modality
    else:
        session.add(
            DerivedMetric(
                user_id=user_id,
                date=metric_date,
                metric_key=key,
                metric_value=value,
                metric_unit=unit,
                modality=modality,
                window=window,
            )
        )


def recalculate_metrics(session: Session, user_id: str, start_date: date, end_date: date) -> None:
    lookback_start = start_date - timedelta(days=40)
    start_dt = datetime.combine(lookback_start, time.min)
    end_dt_exclusive = datetime.combine(end_date + timedelta(days=1), time.min)

    activities = session.exec(
        select(Activity).where(
            Activity.user_id == user_id,
            Activity.start_time >= start_dt,
            Activity.start_time < end_dt_exclusive,
        )
    ).all()

    strength_rows = session.exec(
        select(StrengthSession, StrengthSet)
        .join(StrengthSet, StrengthSet.session_id == StrengthSession.id)
        .where(
            StrengthSession.user_id == user_id,
            StrengthSession.session_date >= lookback_start,
            StrengthSession.session_date <= end_date,
        )
    ).all()

    daily_load: dict[date, float] = defaultdict(float)
    daily_run_distance_km: dict[date, float] = defaultdict(float)
    daily_strength_volume: dict[date, float] = defaultdict(float)
    daily_strength_sessions: dict[date, set[int]] = defaultdict(set)

    for activity in activities:
        d = activity.start_time.date()
        activity_load = activity.training_load
        if activity_load is None:
            activity_load = max(10.0, activity.duration_sec / 60.0 * 1.15)
        daily_load[d] += float(activity_load)

        if activity.activity_type == 'running' and activity.distance_m:
            daily_run_distance_km[d] += activity.distance_m / 1000.0

    for session_row, set_row in strength_rows:
        d = session_row.session_date
        load = float(set_row.load_kg or 0)
        reps = float(set_row.reps or 0)
        if set_row.is_assisted and set_row.assistance_kg:
            load = max(0.0, load - float(set_row.assistance_kg))
        daily_strength_volume[d] += load * reps
        if session_row.id is not None:
            daily_strength_sessions[d].add(session_row.id)

    all_days = _daterange(lookback_start, end_date)

    for d in all_days:
        total_load = daily_load[d] + daily_strength_volume[d] / 45.0
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='total_load',
            value=round(total_load, 2),
            unit='load_units',
            modality='mixed',
            window='daily',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='running_distance_km',
            value=round(daily_run_distance_km[d], 2),
            unit='km',
            modality='running',
            window='daily',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='strength_volume_kg',
            value=round(daily_strength_volume[d], 2),
            unit='kg',
            modality='strength',
            window='daily',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='strength_sessions',
            value=float(len(daily_strength_sessions[d])),
            unit='sessions',
            modality='strength',
            window='daily',
        )

    for d in all_days:
        seven_days = [daily_load[d - timedelta(days=i)] for i in range(0, 7)]
        twenty_eight_days = [daily_load[d - timedelta(days=i)] for i in range(0, 28)]

        acute = sum(seven_days)
        chronic = sum(twenty_eight_days) / 4 if twenty_eight_days else 0
        ratio = acute / chronic if chronic > 0 else 0

        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='acute_load_7d',
            value=round(acute, 2),
            unit='load_units',
            modality='running',
            window='rolling',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='chronic_load_28d',
            value=round(chronic, 2),
            unit='load_units',
            modality='running',
            window='rolling',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=d,
            key='acute_chronic_ratio',
            value=round(ratio, 3),
            unit='ratio',
            modality='running',
            window='rolling',
        )

    weekly_marks = [d for d in all_days if d.weekday() == 0]
    for monday in weekly_marks:
        week_days = [monday + timedelta(days=i) for i in range(0, 7)]
        week_load = sum(daily_load[wd] for wd in week_days)
        week_run_km = sum(daily_run_distance_km[wd] for wd in week_days)
        week_strength_vol = sum(daily_strength_volume[wd] for wd in week_days)

        day_loads = [daily_load[wd] for wd in week_days]
        weekly_monotony = 0.0
        if len({round(v, 2) for v in day_loads}) > 1:
            sd = stdev(day_loads)
            if sd > 0:
                weekly_monotony = mean(day_loads) / sd

        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=monday,
            key='weekly_load',
            value=round(week_load, 2),
            unit='load_units',
            modality='running',
            window='weekly',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=monday,
            key='weekly_distance_km',
            value=round(week_run_km, 2),
            unit='km',
            modality='running',
            window='weekly',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=monday,
            key='weekly_strength_volume_kg',
            value=round(week_strength_vol, 2),
            unit='kg',
            modality='strength',
            window='weekly',
        )
        _upsert_metric(
            session,
            user_id=user_id,
            metric_date=monday,
            key='weekly_monotony',
            value=round(weekly_monotony, 3),
            unit='ratio',
            modality='mixed',
            window='weekly',
        )
