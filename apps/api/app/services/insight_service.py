from __future__ import annotations

from datetime import date, datetime, time, timedelta
from statistics import mean

from sqlmodel import Session, select

from app.models.entities import DailyHealth, DerivedMetric, Insight, SleepSummary, TimelineEvent


def _upsert_insight(
    session: Session,
    user_id: str,
    insight_date: date,
    title: str,
    summary: str,
    severity: str,
) -> None:
    existing = session.exec(
        select(Insight).where(
            Insight.user_id == user_id,
            Insight.date == insight_date,
            Insight.title == title,
        )
    ).first()
    if existing:
        existing.summary = summary
        existing.severity = severity
    else:
        insight = Insight(
            user_id=user_id,
            date=insight_date,
            title=title,
            summary=summary,
            severity=severity,
        )
        session.add(insight)
        session.add(
            TimelineEvent(
                user_id=user_id,
                event_time=datetime.combine(insight_date, time(12, 0)),
                event_type='insight',
                title=title,
                description=summary,
                source='rule',
                tags=['insight', severity],
            )
        )


def generate_recent_insights(session: Session, user_id: str, as_of: date) -> None:
    ratio = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'acute_chronic_ratio',
            DerivedMetric.date == as_of,
            DerivedMetric.window == 'rolling',
        )
    ).first()

    if ratio and ratio.metric_value >= 1.45:
        _upsert_insight(
            session,
            user_id,
            as_of,
            'Riesgo por pico de carga',
            f'El ratio agudo/crónico es {ratio.metric_value:.2f}, lo que indica mayor riesgo de fatiga y lesión.',
            'risk',
        )

    sleep_rows = session.exec(
        select(SleepSummary).where(
            SleepSummary.user_id == user_id,
            SleepSummary.date >= as_of - timedelta(days=6),
            SleepSummary.date <= as_of,
        )
    ).all()
    if sleep_rows:
        avg_sleep = mean([row.sleep_duration_min or 0 for row in sleep_rows])
        if avg_sleep < 390:
            _upsert_insight(
                session,
                user_id,
                as_of,
                'Aviso de deuda de recuperación',
                f'El sueño medio de los últimos 7 días es {avg_sleep:.0f} min, por debajo del objetivo para adaptarte bien.',
                'warning',
            )

    current_rhr = session.exec(
        select(DailyHealth).where(
            DailyHealth.user_id == user_id,
            DailyHealth.date >= as_of - timedelta(days=6),
            DailyHealth.date <= as_of,
            DailyHealth.resting_hr.is_not(None),
        )
    ).all()
    prior_rhr = session.exec(
        select(DailyHealth).where(
            DailyHealth.user_id == user_id,
            DailyHealth.date >= as_of - timedelta(days=13),
            DailyHealth.date <= as_of - timedelta(days=7),
            DailyHealth.resting_hr.is_not(None),
        )
    ).all()

    if current_rhr and prior_rhr:
        current_avg = mean([row.resting_hr or 0 for row in current_rhr])
        prior_avg = mean([row.resting_hr or 0 for row in prior_rhr])
        if current_avg >= prior_avg + 3:
            _upsert_insight(
                session,
                user_id,
                as_of,
                'Deriva de FC en reposo',
                f'La FC en reposo sube {current_avg - prior_avg:.1f} bpm vs la semana previa. Considera descarga o foco en sueño.',
                'warning',
            )

    week_monday = as_of - timedelta(days=as_of.weekday())
    monotony = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'weekly_monotony',
            DerivedMetric.date == week_monday,
            DerivedMetric.window == 'weekly',
        )
    ).first()

    if monotony and monotony.metric_value > 2.0:
        _upsert_insight(
            session,
            user_id,
            as_of,
            'Monotonía de entrenamiento alta',
            f'La monotonía semanal es {monotony.metric_value:.2f}. Añade variación o reduce estrés total para prevenir lesiones.',
            'warning',
        )
