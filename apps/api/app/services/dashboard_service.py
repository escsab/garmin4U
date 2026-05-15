from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from statistics import mean
from typing import Any

from sqlmodel import Session, select

from app.models.entities import (
    Activity,
    DailyHealth,
    DerivedMetric,
    Insight,
    SleepSummary,
    SyncState,
    StrengthSession,
    StrengthSet,
    TimelineEvent,
    TrainingReadiness,
)
from app.schemas.domain import (
    CorrelationSeries,
    CorrelationPoint,
    CorrelationsResponse,
    HealthDashboardResponse,
    HomeOverviewResponse,
    InsightCard,
    KPICard,
    PerformanceDashboardResponse,
    RunningDashboardResponse,
    SeriesMeta,
    StrengthProvenance,
    StrengthDashboardResponse,
    StrengthExerciseTrend,
    StrengthSourceSummary,
    TodayDashboardResponse,
    TodaySignal,
    TodayWorkoutRecommendation,
    TimelineEventResponse,
    TimelineResponse,
    TimeseriesPoint,
)

KEY_EXERCISES = [
    'bench press',
    'pull-up',
    'assisted pull-up',
    'dips',
    'biceps curl',
    'hip thrust',
    'squat',
    'deadlift',
    'core',
]

LEGACY_INSIGHT_TITLES_EN = {
    'Load spike risk',
    'Recovery debt warning',
    'Resting HR drift',
    'High training monotony',
}

TIMELINE_TITLE_ES_MAP = {
    'Load spike risk': 'Riesgo por pico de carga',
    'Recovery debt warning': 'Aviso de deuda de recuperación',
    'Resting HR drift': 'Deriva de FC en reposo',
    'High training monotony': 'Monotonía de entrenamiento alta',
    'Garmin sync completed': 'Sincronización Garmin completada',
    'Daily coaching recommendation': 'Recomendación diaria del coach',
    'Notable health signal': 'Señal de salud destacable',
}

TIMELINE_DESCRIPTION_REPLACEMENTS = [
    ('Today:', 'Hoy:'),
    ('Tomorrow:', 'Mañana:'),
    ('The acute/chronic ratio is', 'El ratio agudo/crónico es'),
    ('which indicates increased fatigue/injury risk.', 'lo que indica mayor riesgo de fatiga y lesión.'),
    ('The average sleep over the last 7 days is', 'El sueño medio de los últimos 7 días es'),
    ('below the target for adaptation.', 'por debajo del objetivo para adaptarte bien.'),
    ('Resting HR has risen', 'La FC en reposo sube'),
    ('vs the prior week.', 'vs la semana previa.'),
    ('Consider deload or sleep focus.', 'Considera descarga o foco en sueño.'),
    ('Weekly monotony is', 'La monotonía semanal es'),
    ('Add variation or reduce total stress to prevent injury.', 'Añade variación o reduce estrés total para prevenir lesiones.'),
]


def _default_dates(start_date: date | None, end_date: date | None, fallback_days: int = 90) -> tuple[date, date]:
    end = end_date or date.today()
    start = start_date or (end - timedelta(days=fallback_days))
    return start, end


def _date_range_to_datetimes(start: date, end: date) -> tuple[datetime, datetime]:
    return datetime.combine(start, time.min), datetime.combine(end + timedelta(days=1), time.min)


def _metric_timeseries(
    session: Session,
    *,
    user_id: str,
    key: str,
    window: str,
    start_date: date,
    end_date: date,
) -> list[TimeseriesPoint]:
    rows = session.exec(
        select(DerivedMetric)
        .where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == key,
            DerivedMetric.window == window,
            DerivedMetric.date >= start_date,
            DerivedMetric.date <= end_date,
        )
        .order_by(DerivedMetric.date)
    ).all()
    return [TimeseriesPoint(date=row.date, value=row.metric_value) for row in rows]


def _series_meta(
    *,
    key: str,
    title: str,
    x_label: str,
    y_label: str,
    unit: str | None,
    granularity: str,
    source_type: str,
    source_name: str,
    interpretation: str,
    note: str | None = None,
) -> SeriesMeta:
    return SeriesMeta(
        key=key,
        title=title,
        x_label=x_label,
        y_label=y_label,
        unit=unit,
        granularity=granularity,  # type: ignore[arg-type]
        source_type=source_type,  # type: ignore[arg-type]
        source_name=source_name,
        interpretation=interpretation,
        note=note,
    )


def _localize_timeline_title(title: str) -> str:
    return TIMELINE_TITLE_ES_MAP.get(title, title)


def _localize_timeline_description(description: str | None) -> str | None:
    if description is None:
        return None

    localized = description
    for source_text, target_text in TIMELINE_DESCRIPTION_REPLACEMENTS:
        localized = localized.replace(source_text, target_text)
    return localized


def _format_minutes_hm(minutes: float | int | None) -> str | None:
    if minutes is None:
        return None
    total_minutes = max(0, int(round(float(minutes))))
    hours, mins = divmod(total_minutes, 60)
    return f'{hours} h {mins:02d} min'


def _latest_non_null_by_date(
    session: Session,
    *,
    model: Any,
    user_id: str,
    date_field: Any,
    value_field: Any,
):
    return session.exec(
        select(model)
        .where(
            model.user_id == user_id,
            value_field.is_not(None),
        )
        .order_by(date_field.desc())
        .limit(1)
    ).first()


def _estimate_readiness(
    sleep_duration_min: float | None,
    stress_avg: float | None,
    body_battery_high: int | None,
) -> int | None:
    # Conservative heuristic when Garmin readiness is not available.
    if sleep_duration_min is None and stress_avg is None and body_battery_high is None:
        return None

    score = 65.0
    if sleep_duration_min is not None:
        if sleep_duration_min < 360:
            score -= 14
        elif sleep_duration_min >= 450:
            score += 6
    if stress_avg is not None:
        if stress_avg >= 38:
            score -= 10
        elif stress_avg <= 20:
            score += 4
    if body_battery_high is not None:
        if body_battery_high < 30:
            score -= 8
        elif body_battery_high >= 70:
            score += 5

    return int(max(30, min(85, round(score))))


def get_today_dashboard(session: Session, user_id: str = 'default-user') -> TodayDashboardResponse:
    requested_date = date.today()

    def _signals_for_day(target_date: date) -> tuple[list[TodaySignal], int, int | None, float | None, float | None]:
        day_health = session.exec(
            select(DailyHealth).where(DailyHealth.user_id == user_id, DailyHealth.date == target_date)
        ).first()
        day_sleep = session.exec(
            select(SleepSummary).where(SleepSummary.user_id == user_id, SleepSummary.date == target_date)
        ).first()
        day_readiness = session.exec(
            select(TrainingReadiness).where(TrainingReadiness.user_id == user_id, TrainingReadiness.date == target_date)
        ).first()

        sleep_min = day_sleep.sleep_duration_min if day_sleep else None
        stress_avg = day_health.stress_avg if day_health else None
        body_battery_high = day_health.body_battery_high if day_health else None
        readiness_estimated = _estimate_readiness(
            sleep_duration_min=sleep_min,
            stress_avg=stress_avg,
            body_battery_high=body_battery_high,
        )
        readiness_score = (
            day_readiness.readiness_score
            if day_readiness and day_readiness.readiness_score is not None
            else readiness_estimated
        )
        readiness_source = (
            'Garmin Training Readiness'
            if day_readiness and day_readiness.readiness_score is not None
            else (
                'Estimación interna basada en sueño/estrés/body battery'
                if readiness_estimated is not None
                else 'No disponible'
            )
        )

        signals: list[TodaySignal] = [
            TodaySignal(
                key='readiness_score',
                label='Preparación de entrenamiento',
                value=readiness_score,
                unit='puntos',
                source_type='direct' if day_readiness and day_readiness.readiness_score is not None else 'estimated',
                source_name=readiness_source,
                status=(
                    'good'
                    if readiness_score is not None and readiness_score >= 70
                    else ('warning' if readiness_score is not None and readiness_score < 55 else 'neutral')
                ),
                note='Si no hay valor directo de Garmin, se usa una estimación conservadora.',
            ),
            TodaySignal(
                key='sleep_duration',
                label='Sueño total',
                value=_format_minutes_hm(sleep_min),
                unit=None,
                source_type='direct',
                source_name='Garmin Sleep',
                status=(
                    'good'
                    if sleep_min is not None and sleep_min >= 420
                    else ('warning' if sleep_min is not None and sleep_min < 390 else 'neutral')
                ),
            ),
            TodaySignal(
                key='resting_hr',
                label='FC en reposo',
                value=day_health.resting_hr if day_health else None,
                unit='bpm',
                source_type='direct',
                source_name='Garmin Health',
                status=(
                    'warning'
                    if day_health and day_health.resting_hr is not None and day_health.resting_hr >= 57
                    else ('good' if day_health and day_health.resting_hr is not None else 'neutral')
                ),
            ),
            TodaySignal(
                key='hrv',
                label='HRV',
                value=round(float(day_health.hrv), 1) if day_health and day_health.hrv is not None else None,
                unit='ms',
                source_type='direct',
                source_name='Garmin Health',
                status='neutral',
            ),
            TodaySignal(
                key='stress',
                label='Estrés medio',
                value=round(float(day_health.stress_avg), 1) if day_health and day_health.stress_avg is not None else None,
                unit='pts',
                source_type='direct',
                source_name='Garmin Health',
                status=(
                    'warning'
                    if day_health and day_health.stress_avg is not None and day_health.stress_avg >= 38
                    else (
                        'good'
                        if day_health and day_health.stress_avg is not None and day_health.stress_avg <= 24
                        else 'neutral'
                    )
                ),
            ),
            TodaySignal(
                key='body_battery_high',
                label='Body Battery (máximo)',
                value=day_health.body_battery_high if day_health else None,
                unit='pts',
                source_type='direct',
                source_name='Garmin Health',
                status=(
                    'warning'
                    if day_health and day_health.body_battery_high is not None and day_health.body_battery_high < 35
                    else (
                        'good'
                        if day_health and day_health.body_battery_high is not None and day_health.body_battery_high >= 65
                        else 'neutral'
                    )
                ),
            ),
            TodaySignal(
                key='steps',
                label='Pasos',
                value=day_health.steps if day_health else None,
                unit='pasos',
                source_type='direct',
                source_name='Garmin Health',
                status='neutral',
                note='Dato parcial si el día no ha terminado.',
            ),
        ]

        available = len([signal for signal in signals if signal.value is not None])
        return signals, available, readiness_score, sleep_min, stress_avg

    sync_rows = session.exec(select(SyncState).where(SyncState.user_id == user_id)).all()
    last_sync_at = max((row.last_synced_at for row in sync_rows if row.last_synced_at), default=None)
    last_sync_status = 'never'
    if sync_rows:
        if any(row.last_status == 'error' for row in sync_rows):
            last_sync_status = 'error'
        elif all(row.last_status == 'ok' for row in sync_rows):
            last_sync_status = 'ok'
        else:
            last_sync_status = 'partial'

    today_signals, today_available, _, _, _ = _signals_for_day(requested_date)
    total_signals = len(today_signals)
    has_today_data = today_available > 0

    display_date = requested_date
    display_signals = today_signals
    display_available = today_available
    display_readiness_score: int | None = None
    display_sleep_min: float | None = None
    display_stress_avg: float | None = None
    is_fallback = False
    fallback_reason: str | None = None

    if not has_today_data:
        # Use actual available historical dates (health/sleep/readiness) instead of a fixed 30-day loop.
        candidate_dates: set[date] = set()
        candidate_dates.update(
            session.exec(
                select(DailyHealth.date).where(DailyHealth.user_id == user_id, DailyHealth.date <= requested_date)
            ).all()
        )
        candidate_dates.update(
            session.exec(
                select(SleepSummary.date).where(SleepSummary.user_id == user_id, SleepSummary.date <= requested_date)
            ).all()
        )
        candidate_dates.update(
            session.exec(
                select(TrainingReadiness.date).where(
                    TrainingReadiness.user_id == user_id, TrainingReadiness.date <= requested_date
                )
            ).all()
        )

        ordered_candidates = sorted((d for d in candidate_dates if d < requested_date), reverse=True)
        best_partial: tuple[date, list[TodaySignal], int, int | None, float | None, float | None] | None = None

        for candidate_date in ordered_candidates:
            cand_signals, cand_available, cand_readiness, cand_sleep_min, cand_stress_avg = _signals_for_day(
                candidate_date
            )
            if cand_available >= 4:
                display_date = candidate_date
                display_signals = cand_signals
                display_available = cand_available
                display_readiness_score = cand_readiness
                display_sleep_min = cand_sleep_min
                display_stress_avg = cand_stress_avg
                is_fallback = True
                fallback_reason = 'latest_complete_day'
                break
            if cand_available > 0 and best_partial is None:
                best_partial = (
                    candidate_date,
                    cand_signals,
                    cand_available,
                    cand_readiness,
                    cand_sleep_min,
                    cand_stress_avg,
                )

        if not is_fallback and best_partial is not None:
            (
                display_date,
                display_signals,
                display_available,
                display_readiness_score,
                display_sleep_min,
                display_stress_avg,
            ) = best_partial
            is_fallback = True
            fallback_reason = 'latest_partial_day'
    else:
        _, _, display_readiness_score, display_sleep_min, display_stress_avg = _signals_for_day(display_date)

    data_completeness = int(round((display_available / max(total_signals, 1)) * 100))
    today_completeness = int(round((today_available / max(total_signals, 1)) * 100))

    recent_load_rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'total_load',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= display_date - timedelta(days=6),
            DerivedMetric.date <= display_date,
        )
        .order_by(DerivedMetric.date)
    ).all()
    recent_load_values = [float(row.metric_value) for row in recent_load_rows]
    load_7d_avg = mean(recent_load_values) if recent_load_values else 0.0
    load_3d_avg = mean(recent_load_values[-3:]) if len(recent_load_values) >= 3 else load_7d_avg
    load_pressure = load_7d_avg > 0 and load_3d_avg >= load_7d_avg * 1.22

    confidence = 'high'
    certainty = 'firm'
    if display_available < 4:
        confidence = 'low'
        certainty = 'suggestion'
    elif display_available < 6:
        confidence = 'medium'
        certainty = 'suggestion'

    rationale: list[str] = []
    if display_readiness_score is not None:
        rationale.append(f'Preparación actual: {display_readiness_score} puntos.')
    if display_sleep_min is not None:
        sleep_text = _format_minutes_hm(display_sleep_min)
        if sleep_text is not None:
            rationale.append(f'Sueño de anoche: {sleep_text}.')
    if display_stress_avg is not None:
        rationale.append(f'Estrés medio: {display_stress_avg:.1f}.')
    if recent_load_values:
        rationale.append(f'Carga media últimos 7 días: {load_7d_avg:.1f}.')
        if load_pressure:
            rationale.append('La carga reciente (3 días) está por encima de tu media semanal.')
    if is_fallback and display_date != requested_date:
        rationale.append(f'Contexto calculado con datos de {display_date.isoformat()} (último día disponible).')

    if display_readiness_score is not None and display_readiness_score < 55 or (
        display_sleep_min is not None and display_sleep_min < 380
    ):
        workout = TodayWorkoutRecommendation(
            session_type='Recuperación activa',
            objective='Reducir fatiga acumulada y mejorar disponibilidad para próximos días duros.',
            intensity_guidance='Zona 1-2, RPE 4-5, 30-45 min. Evita series pesadas y fallo muscular.',
            rationale=rationale or ['Datos incompletos: prioriza sesión conservadora.'],
            certainty=certainty,  # type: ignore[arg-type]
            confidence=confidence,  # type: ignore[arg-type]
            note='Prioridad: sostenibilidad y prevención de picos de fatiga.',
        )
        status_summary = 'Recuperación prioritaria'
    elif display_readiness_score is not None and display_readiness_score >= 70 and not load_pressure:
        workout = TodayWorkoutRecommendation(
            session_type='Calidad controlada',
            objective='Aplicar estímulo de progreso sin comprometer la recuperación del bloque.',
            intensity_guidance='Elige 1 modalidad principal (running de calidad o fuerza pesada), no ambas intensas el mismo día.',
            rationale=rationale or ['Buen contexto de recuperación para estímulo de calidad.'],
            certainty=certainty,  # type: ignore[arg-type]
            confidence=confidence,  # type: ignore[arg-type]
            note='Si haces running de calidad, baja intensidad de fuerza, y viceversa.',
        )
        status_summary = 'Listo para apretar'
    else:
        workout = TodayWorkoutRecommendation(
            session_type='Sesión mixta moderada',
            objective='Sostener consistencia semanal y equilibrio fuerza-running.',
            intensity_guidance='RPE 6-7. Trabajo submáximo, técnica limpia, sin buscar récords hoy.',
            rationale=rationale or ['Señales mixtas: progresión prudente.'],
            certainty=certainty,  # type: ignore[arg-type]
            confidence=confidence,  # type: ignore[arg-type]
            note='Prioriza terminar con sensación de control y margen para mañana.',
        )
        status_summary = 'Estado intermedio estable'

    if is_fallback:
        if fallback_reason == 'latest_complete_day':
            key_message = (
                f'Sin datos cerrados hoy. Mostrando {display_date.isoformat()}, '
                'último día completo con datos para mantener la página útil.'
            )
        elif fallback_reason == 'latest_partial_day':
            key_message = (
                f'Sin datos cerrados hoy. Mostrando {display_date.isoformat()}, '
                'último día parcial disponible.'
            )
        else:
            key_message = f'Se muestra el último día disponible: {display_date.isoformat()}.'
    elif display_available == 0:
        if last_sync_status == 'ok':
            key_message = (
                'Sincronización correcta, pero aún no hay datos utilizables. '
                'Puede ser por retraso de publicación en Garmin o falta de histórico.'
            )
        elif last_sync_status == 'error':
            key_message = 'No hay datos y la última sincronización falló. Reintenta sync y revisa credenciales.'
        else:
            key_message = 'Aún no hay datos. Ejecuta sincronización para poblar señales diarias.'
    elif confidence == 'low':
        key_message = 'Hay datos parciales de hoy. La recomendación es orientativa.'
    else:
        key_message = 'Estado diario actualizado con datos disponibles de hoy.'

    return TodayDashboardResponse(
        date=requested_date,
        display_date=display_date,
        is_fallback=is_fallback,
        fallback_reason=fallback_reason,
        has_today_data=has_today_data,
        today_data_completeness_pct=today_completeness,
        today_available_signals=today_available,
        total_signals=total_signals,
        status_summary=status_summary,
        key_message=key_message,
        data_completeness_pct=data_completeness,
        last_sync_at=last_sync_at,
        last_sync_status=last_sync_status,
        signals=display_signals,
        workout=workout,
    )


def get_home_overview(session: Session, user_id: str = 'default-user') -> HomeOverviewResponse:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    latest_health_any = session.exec(
        select(DailyHealth).where(DailyHealth.user_id == user_id).order_by(DailyHealth.date.desc()).limit(1)
    ).first()
    latest_health_rhr = _latest_non_null_by_date(
        session,
        model=DailyHealth,
        user_id=user_id,
        date_field=DailyHealth.date,
        value_field=DailyHealth.resting_hr,
    )
    latest_sleep_duration = _latest_non_null_by_date(
        session,
        model=SleepSummary,
        user_id=user_id,
        date_field=SleepSummary.date,
        value_field=SleepSummary.sleep_duration_min,
    )
    latest_readiness = _latest_non_null_by_date(
        session,
        model=TrainingReadiness,
        user_id=user_id,
        date_field=TrainingReadiness.date,
        value_field=TrainingReadiness.readiness_score,
    )
    readiness_estimated = (
        _estimate_readiness(
            latest_sleep_duration.sleep_duration_min if latest_sleep_duration else None,
            latest_health_any.stress_avg if latest_health_any else None,
            latest_health_any.body_battery_high if latest_health_any else None,
        )
        if latest_readiness is None
        else None
    )
    readiness_value = latest_readiness.readiness_score if latest_readiness else readiness_estimated

    week_load_row = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'weekly_load',
            DerivedMetric.window == 'weekly',
            DerivedMetric.date == week_start,
        )
    ).first()

    consistency_rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'total_load',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= today - timedelta(days=13),
            DerivedMetric.date <= today,
        )
    ).all()
    training_days = len([row for row in consistency_rows if row.metric_value >= 30])

    insights = session.exec(
        select(Insight)
        .where(Insight.user_id == user_id, Insight.date >= today - timedelta(days=7))
        .order_by(Insight.date.desc())
        .limit(4)
    ).all()
    insights = [ins for ins in insights if ins.title not in LEGACY_INSIGHT_TITLES_EN]

    kpis = [
        KPICard(
            key='readiness',
            label='Preparación (estimada)' if latest_readiness is None and readiness_estimated is not None else 'Preparación',
            value=readiness_value,
            unit='score',
            status=(
                'good'
                if readiness_value is not None and readiness_value >= 70
                else ('warning' if readiness_value is not None else 'neutral')
            ),
        ),
        KPICard(
            key='weekly_load',
            label='Carga semanal actual',
            value=round(week_load_row.metric_value, 1) if week_load_row else None,
            unit='load',
            status='neutral',
        ),
        KPICard(
            key='resting_hr',
            label='FC en reposo',
            value=latest_health_rhr.resting_hr if latest_health_rhr else None,
            unit='bpm',
            status=(
                'warning'
                if latest_health_rhr and latest_health_rhr.resting_hr and latest_health_rhr.resting_hr > 56
                else ('good' if latest_health_rhr and latest_health_rhr.resting_hr is not None else 'neutral')
            ),
        ),
        KPICard(
            key='sleep',
            label='Último sueño',
            value=_format_minutes_hm(latest_sleep_duration.sleep_duration_min) if latest_sleep_duration else None,
            unit=None,
            status=(
                'warning'
                if latest_sleep_duration
                and latest_sleep_duration.sleep_duration_min is not None
                and latest_sleep_duration.sleep_duration_min < 390
                else (
                    'good'
                    if latest_sleep_duration and latest_sleep_duration.sleep_duration_min is not None
                    else 'neutral'
                )
            ),
        ),
        KPICard(
            key='consistency',
            label='Días de entrenamiento (14d)',
            value=training_days,
            unit='días',
            status='good' if training_days >= 8 else 'warning',
        ),
    ]

    readiness = {
        'readiness_score': readiness_value,
        'readiness_source': 'garmin' if latest_readiness else ('estimated' if readiness_estimated is not None else None),
        'recovery_time_hours': latest_readiness.recovery_time_hours if latest_readiness else None,
        'body_battery_high': latest_health_any.body_battery_high if latest_health_any else None,
        'stress_avg': latest_health_any.stress_avg if latest_health_any else None,
    }

    return HomeOverviewResponse(
        kpis=kpis,
        insights=[
            InsightCard(title=ins.title, summary=ins.summary, severity=ins.severity) for ins in insights
        ],
        readiness=readiness,
    )


def get_health_dashboard(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> HealthDashboardResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=120)

    health_rows = session.exec(
        select(DailyHealth)
        .where(DailyHealth.user_id == user_id, DailyHealth.date >= start, DailyHealth.date <= end)
        .order_by(DailyHealth.date)
    ).all()
    sleep_rows = session.exec(
        select(SleepSummary)
        .where(SleepSummary.user_id == user_id, SleepSummary.date >= start, SleepSummary.date <= end)
        .order_by(SleepSummary.date)
    ).all()

    metric_map: dict[str, list[TimeseriesPoint]] = {
        'resting_hr': [TimeseriesPoint(date=row.date, value=row.resting_hr) for row in health_rows],
        'hrv': [TimeseriesPoint(date=row.date, value=row.hrv) for row in health_rows],
        'stress': [TimeseriesPoint(date=row.date, value=row.stress_avg) for row in health_rows],
        'steps': [TimeseriesPoint(date=row.date, value=row.steps) for row in health_rows],
        'weight_kg': [TimeseriesPoint(date=row.date, value=row.weight_kg) for row in health_rows],
        'body_battery_high': [TimeseriesPoint(date=row.date, value=row.body_battery_high) for row in health_rows],
        'sleep_min': [TimeseriesPoint(date=row.date, value=row.sleep_duration_min) for row in sleep_rows],
        'sleep_score': [TimeseriesPoint(date=row.date, value=row.sleep_score) for row in sleep_rows],
    }

    baselines: dict[str, float | None] = {}
    for key, points in metric_map.items():
        values = [float(p.value) for p in points if p.value is not None]
        baselines[key] = round(mean(values), 2) if values else None

    anomalies_rows = session.exec(
        select(Insight)
        .where(Insight.user_id == user_id, Insight.date >= end - timedelta(days=14), Insight.severity != 'info')
        .order_by(Insight.date.desc())
    ).all()
    anomalies_rows = [row for row in anomalies_rows if row.title not in LEGACY_INSIGHT_TITLES_EN]

    anomalies = [
        InsightCard(title=row.title, summary=row.summary, severity=row.severity) for row in anomalies_rows
    ]
    metric_meta = {
        'resting_hr': _series_meta(
            key='resting_hr',
            title='Frecuencia cardíaca en reposo',
            x_label='Fecha (día)',
            y_label='FC en reposo (bpm)',
            unit='bpm',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Un aumento sostenido puede indicar estrés fisiológico o recuperación insuficiente.',
        ),
        'hrv': _series_meta(
            key='hrv',
            title='Variabilidad cardíaca (HRV)',
            x_label='Fecha (día)',
            y_label='HRV (ms)',
            unit='ms',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Suele bajar en periodos de estrés/fatiga y subir con mejor recuperación.',
        ),
        'stress': _series_meta(
            key='stress',
            title='Estrés medio diario',
            x_label='Fecha (día)',
            y_label='Estrés (puntos)',
            unit='pts',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Sirve para identificar carga de estrés no deportiva que afecta el rendimiento.',
        ),
        'steps': _series_meta(
            key='steps',
            title='Pasos diarios',
            x_label='Fecha (día)',
            y_label='Pasos',
            unit='pasos',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Contextualiza actividad total y posible fatiga extra fuera del plan.',
            note='En el día actual puede verse parcial.',
        ),
        'weight_kg': _series_meta(
            key='weight_kg',
            title='Peso corporal',
            x_label='Fecha (día)',
            y_label='Peso (kg)',
            unit='kg',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Útil para seguimiento de tendencia y relación con carga/recuperación.',
        ),
        'body_battery_high': _series_meta(
            key='body_battery_high',
            title='Body Battery máximo',
            x_label='Fecha (día)',
            y_label='Body Battery (puntos)',
            unit='pts',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Health',
            interpretation='Refleja el punto más alto de energía percibida durante el día.',
        ),
        'sleep_min': _series_meta(
            key='sleep_min',
            title='Duración de sueño',
            x_label='Fecha (noche)',
            y_label='Sueño (h:min)',
            unit='min',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Sleep',
            interpretation='Base para adaptar intensidad y gestionar acumulación de fatiga.',
            note='Visualización en formato horas:minutos.',
        ),
        'sleep_score': _series_meta(
            key='sleep_score',
            title='Puntuación de sueño',
            x_label='Fecha (noche)',
            y_label='Puntuación de sueño',
            unit='score',
            granularity='daily',
            source_type='direct',
            source_name='Garmin Sleep',
            interpretation='Indicador resumido de calidad de sueño reportado por Garmin.',
        ),
    }

    return HealthDashboardResponse(
        metrics=metric_map,
        baselines=baselines,
        anomalies=anomalies,
        metric_meta=metric_meta,
    )


def get_performance_dashboard(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> PerformanceDashboardResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=120)
    start_dt, end_dt_exclusive = _date_range_to_datetimes(start, end)

    weekly_load = _metric_timeseries(
        session,
        user_id=user_id,
        key='weekly_load',
        window='weekly',
        start_date=start,
        end_date=end,
    )
    acute_chronic_ratio = _metric_timeseries(
        session,
        user_id=user_id,
        key='acute_chronic_ratio',
        window='rolling',
        start_date=start,
        end_date=end,
    )

    daily_load = _metric_timeseries(
        session,
        user_id=user_id,
        key='total_load',
        window='daily',
        start_date=start,
        end_date=end,
    )
    consistency = [
        TimeseriesPoint(date=row.date, value=1 if (row.value or 0) >= 30 else 0) for row in daily_load
    ]

    running_activities = session.exec(
        select(Activity)
        .where(
            Activity.user_id == user_id,
            Activity.activity_type == 'running',
            Activity.start_time >= start_dt,
            Activity.start_time < end_dt_exclusive,
            Activity.distance_m.is_not(None),
        )
        .order_by(Activity.start_time)
    ).all()

    vo2_estimate_points: list[TimeseriesPoint] = []
    for activity in running_activities:
        if not activity.distance_m or not activity.duration_sec:
            continue
        distance_km = activity.distance_m / 1000
        pace_min_per_km = (activity.duration_sec / 60) / max(distance_km, 0.1)
        vo2 = max(25.0, 72 - pace_min_per_km * 6.2)
        vo2_estimate_points.append(TimeseriesPoint(date=activity.start_time.date(), value=round(vo2, 2)))

    metric_meta = {
        'weekly_load': _series_meta(
            key='weekly_load',
            title='Carga semanal total',
            x_label='Semana (inicio en lunes)',
            y_label='Carga semanal (u)',
            unit='u',
            granularity='weekly',
            source_type='derived',
            source_name='Derivado interno desde actividades + fuerza',
            interpretation='Permite detectar progresión, descargas y picos excesivos.',
        ),
        'acute_chronic_ratio': _series_meta(
            key='acute_chronic_ratio',
            title='Ratio carga aguda/crónica',
            x_label='Fecha (rolling)',
            y_label='Ratio agudo/crónico',
            unit='ratio',
            granularity='rolling',
            source_type='derived',
            source_name='Derivado interno (7d vs 28d)',
            interpretation='Cuando sube demasiado rápido, aumenta riesgo de fatiga y lesión.',
            note='Es una métrica inferida; no es un campo Garmin directo.',
        ),
        'consistency': _series_meta(
            key='consistency',
            title='Consistencia diaria de entrenamiento',
            x_label='Fecha (día)',
            y_label='Día con entrenamiento (0/1)',
            unit='flag',
            granularity='daily',
            source_type='derived',
            source_name='Derivado interno desde carga diaria',
            interpretation='Mide adherencia regular frente a bloques irregulares.',
            note='Se marca 1 cuando la carga diaria supera umbral mínimo.',
        ),
        'vo2_estimate': _series_meta(
            key='vo2_estimate',
            title='Estimación de VO2',
            x_label='Fecha (sesión)',
            y_label='VO2 estimado',
            unit='ml/kg/min',
            granularity='per_session',
            source_type='estimated',
            source_name='Estimación interna basada en ritmo y distancia de running',
            interpretation='Se usa como tendencia relativa; no sustituye una medición de laboratorio.',
        ),
    }

    return PerformanceDashboardResponse(
        weekly_load=weekly_load,
        acute_chronic_ratio=acute_chronic_ratio,
        consistency=consistency,
        vo2_estimate=vo2_estimate_points,
        metric_meta=metric_meta,
    )


def get_running_dashboard(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> RunningDashboardResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=180)
    start_dt, end_dt_exclusive = _date_range_to_datetimes(start, end)

    weekly_distance = _metric_timeseries(
        session,
        user_id=user_id,
        key='weekly_distance_km',
        window='weekly',
        start_date=start,
        end_date=end,
    )

    runs = session.exec(
        select(Activity)
        .where(
            Activity.user_id == user_id,
            Activity.activity_type == 'running',
            Activity.start_time >= start_dt,
            Activity.start_time < end_dt_exclusive,
        )
        .order_by(Activity.start_time)
    ).all()

    pace_points: list[TimeseriesPoint] = []
    hr_points: list[TimeseriesPoint] = []
    long_run_map: dict[date, float] = defaultdict(float)
    quality_map: dict[date, int] = defaultdict(int)

    for run in runs:
        d = run.start_time.date()
        if run.distance_m and run.duration_sec and run.distance_m > 0:
            pace = (run.duration_sec / 60) / (run.distance_m / 1000)
            pace_points.append(TimeseriesPoint(date=d, value=round(pace, 2)))
        hr_points.append(TimeseriesPoint(date=d, value=run.avg_hr))

        week_start = d - timedelta(days=d.weekday())
        long_run_map[week_start] = max(long_run_map[week_start], (run.distance_m or 0) / 1000)
        is_quality = (run.training_load or 0) >= 85 or (run.avg_hr or 0) >= 154
        if is_quality:
            quality_map[week_start] += 1

    long_run_series = [
        TimeseriesPoint(date=wk, value=round(dist, 2)) for wk, dist in sorted(long_run_map.items())
    ]
    quality_series = [
        TimeseriesPoint(date=wk, value=count) for wk, count in sorted(quality_map.items())
    ]

    metric_meta = {
        'weekly_distance_km': _series_meta(
            key='weekly_distance_km',
            title='Distancia semanal de running',
            x_label='Semana (inicio en lunes)',
            y_label='Distancia (km)',
            unit='km',
            granularity='weekly',
            source_type='derived',
            source_name='Derivado interno desde actividades Garmin de carrera',
            interpretation='Base para el progreso aeróbico y la tolerancia de volumen.',
        ),
        'pace_trend_min_per_km': _series_meta(
            key='pace_trend_min_per_km',
            title='Ritmo medio por sesión',
            x_label='Fecha (sesión)',
            y_label='Ritmo (min/km)',
            unit='min/km',
            granularity='per_session',
            source_type='derived',
            source_name='Derivado interno desde distancia y duración Garmin',
            interpretation='Ayuda a revisar eficiencia y adaptación al mismo esfuerzo.',
        ),
        'hr_trend': _series_meta(
            key='hr_trend',
            title='Frecuencia cardíaca media de carrera',
            x_label='Fecha (sesión)',
            y_label='FC media (bpm)',
            unit='bpm',
            granularity='per_session',
            source_type='direct',
            source_name='Garmin Activity',
            interpretation='Contextualiza coste cardíaco de las sesiones de running.',
        ),
        'long_run_distance_km': _series_meta(
            key='long_run_distance_km',
            title='Tirada larga por semana',
            x_label='Semana (inicio en lunes)',
            y_label='Distancia tirada larga (km)',
            unit='km',
            granularity='weekly',
            source_type='derived',
            source_name='Derivado interno desde actividades Garmin de carrera',
            interpretation='Muestra el estímulo de fondo aeróbico semanal.',
        ),
        'quality_sessions': _series_meta(
            key='quality_sessions',
            title='Sesiones de calidad por semana',
            x_label='Semana (inicio en lunes)',
            y_label='Nº sesiones de calidad',
            unit='sesiones',
            granularity='weekly',
            source_type='derived',
            source_name='Regla interna sobre carga/FC de sesiones running',
            interpretation='Controla densidad de intensidad para evitar sobrecarga.',
            note='Clasificación heurística: no es etiqueta oficial Garmin.',
        ),
    }

    return RunningDashboardResponse(
        weekly_distance_km=weekly_distance,
        pace_trend_min_per_km=pace_points,
        hr_trend=hr_points,
        long_run_distance_km=long_run_series,
        quality_sessions=quality_series,
        metric_meta=metric_meta,
    )


def _estimate_1rm(load_kg: float | None, reps: int | None) -> float | None:
    if load_kg is None or reps is None or reps <= 0:
        return None
    return load_kg * (1 + reps / 30)


def get_strength_dashboard(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> StrengthDashboardResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=180)

    weekly_volume = _metric_timeseries(
        session,
        user_id=user_id,
        key='weekly_strength_volume_kg',
        window='weekly',
        start_date=start,
        end_date=end,
    )

    sessions = session.exec(
        select(StrengthSession)
        .where(
            StrengthSession.user_id == user_id,
            StrengthSession.session_date >= start,
            StrengthSession.session_date <= end,
        )
        .order_by(StrengthSession.session_date)
    ).all()

    session_counts: dict[date, int] = defaultdict(int)
    for sess in sessions:
        week_start = sess.session_date - timedelta(days=sess.session_date.weekday())
        session_counts[week_start] += 1
    weekly_sessions = [
        TimeseriesPoint(date=week, value=count) for week, count in sorted(session_counts.items())
    ]

    source_session_counts: dict[str, set[int]] = defaultdict(set)
    for session_row in sessions:
        if session_row.id is not None:
            source_session_counts[session_row.source].add(session_row.id)

    set_rows = session.exec(
        select(StrengthSession, StrengthSet)
        .join(StrengthSet, StrengthSet.session_id == StrengthSession.id)
        .where(
            StrengthSession.user_id == user_id,
            StrengthSession.session_date >= start,
            StrengthSession.session_date <= end,
        )
    ).all()

    exercise_volume_map: dict[str, dict[date, float]] = defaultdict(lambda: defaultdict(float))
    exercise_1rm_map: dict[str, dict[date, float]] = defaultdict(dict)
    source_set_counts: dict[str, int] = defaultdict(int)

    for sess, set_row in set_rows:
        exercise = (set_row.exercise or '').strip().lower()
        if not exercise:
            continue
        day = sess.session_date
        source_set_counts[sess.source] += 1

        effective_load = set_row.load_kg or 0.0
        if set_row.is_assisted and set_row.assistance_kg:
            effective_load = max(0.0, effective_load - set_row.assistance_kg)

        reps = set_row.reps or 0
        exercise_volume_map[exercise][day] += effective_load * reps

        est_1rm = _estimate_1rm(effective_load, set_row.reps)
        if est_1rm is not None:
            prev = exercise_1rm_map[exercise].get(day)
            if prev is None or est_1rm > prev:
                exercise_1rm_map[exercise][day] = est_1rm

    trends: list[StrengthExerciseTrend] = []

    def exercise_priority(name: str) -> tuple[int, str]:
        for i, key_ex in enumerate(KEY_EXERCISES):
            if key_ex in name:
                return i, name
        return 999, name

    for exercise in sorted(exercise_volume_map.keys(), key=exercise_priority)[:8]:
        vol_series = [
            TimeseriesPoint(date=d, value=round(v, 2)) for d, v in sorted(exercise_volume_map[exercise].items())
        ]
        rm_series = [
            TimeseriesPoint(date=d, value=round(v, 2)) for d, v in sorted(exercise_1rm_map[exercise].items())
        ]
        trends.append(
            StrengthExerciseTrend(
                exercise=exercise,
                volume=vol_series,
                best_estimated_1rm=rm_series,
            )
        )

    source_summaries = [
        StrengthSourceSummary(
            source=source_key,
            sessions=len(source_session_counts.get(source_key, set())),
            sets=source_set_counts.get(source_key, 0),
        )
        for source_key in sorted(set(source_session_counts.keys()) | set(source_set_counts.keys()))
    ]
    primary_source = source_summaries[0].source if len(source_summaries) == 1 else 'mixed'
    provenance = StrengthProvenance(
        primary_source=primary_source,
        source_summaries=source_summaries,
        notes=[
            'Los datos de fuerza de esta vista provienen de sesiones importadas/manuales con sets/reps/carga.',
            'Garmin suele aportar bien la actividad de fuerza, pero no siempre trae detalle estructurado de series/carga por ejercicio.',
            'El 1RM mostrado es estimado (fórmula de Epley), no una medición directa.',
            'En ejercicios con asistencia (p. ej. dominadas asistidas) el volumen usa carga efectiva = carga - asistencia.',
        ],
    )
    metric_meta = {
        'weekly_volume_kg': _series_meta(
            key='weekly_volume_kg',
            title='Volumen semanal de fuerza',
            x_label='Semana (inicio en lunes)',
            y_label='Volumen total (kg)',
            unit='kg',
            granularity='weekly',
            source_type='derived',
            source_name='Derivado interno desde sets importados/manuales',
            interpretation='Carga total movida por semana para controlar estímulo muscular acumulado.',
        ),
        'weekly_sessions': _series_meta(
            key='weekly_sessions',
            title='Frecuencia semanal de fuerza',
            x_label='Semana (inicio en lunes)',
            y_label='Sesiones de fuerza',
            unit='sesiones',
            granularity='weekly',
            source_type='derived',
            source_name='Derivado interno desde sesiones de fuerza registradas',
            interpretation='Ayuda a seguir constancia y distribución del trabajo de fuerza.',
        ),
        'exercise_volume': _series_meta(
            key='exercise_volume',
            title='Volumen por ejercicio',
            x_label='Fecha (sesión)',
            y_label='Volumen (kg)',
            unit='kg',
            granularity='per_session',
            source_type='derived',
            source_name='Derivado interno desde sets importados/manuales',
            interpretation='Permite analizar progresión específica por movimiento.',
        ),
        'exercise_best_estimated_1rm': _series_meta(
            key='exercise_best_estimated_1rm',
            title='Mejor 1RM estimado por ejercicio',
            x_label='Fecha (sesión)',
            y_label='1RM estimado (kg)',
            unit='kg',
            granularity='per_session',
            source_type='estimated',
            source_name='Estimación Epley sobre sets con carga y repeticiones',
            interpretation='Tendencia de fuerza máxima estimada; no sustituye un test real de 1RM.',
        ),
    }

    return StrengthDashboardResponse(
        weekly_volume_kg=weekly_volume,
        weekly_sessions=weekly_sessions,
        key_exercises=trends,
        metric_meta=metric_meta,
        provenance=provenance,
    )


def get_correlations(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> CorrelationsResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=120)

    sleep_rows = session.exec(
        select(SleepSummary)
        .where(SleepSummary.user_id == user_id, SleepSummary.date >= start, SleepSummary.date <= end)
        .order_by(SleepSummary.date)
    ).all()

    load_rows = session.exec(
        select(DerivedMetric)
        .where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'total_load',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= start,
            DerivedMetric.date <= end + timedelta(days=1),
        )
    ).all()
    load_by_date = {row.date: row.metric_value for row in load_rows}

    sleep_vs_next_load: list[CorrelationPoint] = []
    for row in sleep_rows:
        next_load = load_by_date.get(row.date + timedelta(days=1))
        if row.sleep_duration_min is None or next_load is None:
            continue
        sleep_vs_next_load.append(
            CorrelationPoint(
                x=float(row.sleep_duration_min),
                y=float(next_load),
                label=row.date.isoformat(),
            )
        )

    stress_rows = session.exec(
        select(DailyHealth).where(
            DailyHealth.user_id == user_id,
            DailyHealth.date >= start,
            DailyHealth.date <= end,
            DailyHealth.stress_avg.is_not(None),
        )
    ).all()
    readiness_rows = session.exec(
        select(TrainingReadiness).where(
            TrainingReadiness.user_id == user_id,
            TrainingReadiness.date >= start,
            TrainingReadiness.date <= end,
            TrainingReadiness.readiness_score.is_not(None),
        )
    ).all()
    readiness_by_date = {row.date: row.readiness_score for row in readiness_rows}

    stress_vs_readiness = [
        CorrelationPoint(x=float(row.stress_avg), y=float(readiness_by_date[row.date]), label=row.date.isoformat())
        for row in stress_rows
        if row.date in readiness_by_date and row.stress_avg is not None
    ]

    weekly_run_rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'weekly_distance_km',
            DerivedMetric.window == 'weekly',
            DerivedMetric.date >= start,
            DerivedMetric.date <= end,
        )
    ).all()
    daily_strength_sessions_rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'strength_sessions',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= start,
            DerivedMetric.date <= end,
        )
    ).all()

    weekly_run_km = {row.date: float(row.metric_value) for row in weekly_run_rows}
    weekly_strength_sessions: dict[date, float] = defaultdict(float)
    for row in daily_strength_sessions_rows:
        week_start = row.date - timedelta(days=row.date.weekday())
        weekly_strength_sessions[week_start] += float(row.metric_value)

    weekly_dates = sorted(set(weekly_run_km.keys()) & set(weekly_strength_sessions.keys()))
    weekly_run_vs_strength_frequency = [
        CorrelationPoint(
            x=round(weekly_run_km[d], 2),
            y=round(weekly_strength_sessions[d], 2),
            label=d.isoformat(),
        )
        for d in weekly_dates
    ]

    daily_readiness_rows = session.exec(
        select(TrainingReadiness).where(
            TrainingReadiness.user_id == user_id,
            TrainingReadiness.date >= start,
            TrainingReadiness.date <= end,
            TrainingReadiness.readiness_score.is_not(None),
        )
    ).all()
    daily_total_load_rows = session.exec(
        select(DerivedMetric).where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'total_load',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= start,
            DerivedMetric.date <= end,
        )
    ).all()
    daily_load_by_date = {row.date: float(row.metric_value) for row in daily_total_load_rows}
    readiness_vs_load = [
        CorrelationPoint(
            x=float(row.readiness_score),
            y=float(daily_load_by_date[row.date]),
            label=row.date.isoformat(),
        )
        for row in daily_readiness_rows
        if row.readiness_score is not None and row.date in daily_load_by_date
    ]

    charts = [
        CorrelationSeries(
            key='sleep_vs_next_day_load',
            title='Sueño nocturno vs carga tolerada al día siguiente',
            question='¿Cuando duermo más, tolero mejor la carga al día siguiente?',
            why_it_matters='Ayuda a decidir si conviene programar días duros después de noches sólidas.',
            x_label='Sueño de la noche previa (h:min)',
            y_label='Carga del día siguiente (u)',
            x_unit='min',
            y_unit='u',
            aggregation_window='diario (Noche D -> Entreno D+1)',
            source_type='mixed',
            source_name='Garmin Sleep + métrica derivada de carga diaria',
            normalization_note='La comparación usa pares consecutivos de días y omite días incompletos. El sueño se muestra en h:min.',
            points=sleep_vs_next_load,
        ),
        CorrelationSeries(
            key='stress_vs_readiness',
            title='Estrés diario vs preparación para entrenar',
            question='¿El estrés alto coincide con menor preparación?',
            why_it_matters='Permite evitar forzar intensidad cuando el contexto fisiológico es adverso.',
            x_label='Estrés diario (pts)',
            y_label='Training Readiness (pts)',
            x_unit='pts',
            y_unit='pts',
            aggregation_window='diario (mismo día)',
            source_type='direct',
            source_name='Garmin Health + Garmin Training Readiness',
            points=stress_vs_readiness,
        ),
        CorrelationSeries(
            key='weekly_running_km_vs_strength_sessions',
            title='Volumen de running semanal vs frecuencia de fuerza semanal',
            question='¿Mis semanas de más running desplazan mis sesiones de fuerza?',
            why_it_matters='Ayuda a balancear el modelo híbrido para progresar sin sacrificar una modalidad.',
            x_label='Running semanal (km)',
            y_label='Sesiones de fuerza por semana',
            x_unit='km',
            y_unit='sesiones',
            aggregation_window='semanal (lunes-domingo)',
            source_type='derived',
            source_name='Derivado interno desde Garmin running + sesiones de fuerza registradas',
            normalization_note='Ambas métricas se agregan a semana natural para comparabilidad.',
            points=weekly_run_vs_strength_frequency,
        ),
        CorrelationSeries(
            key='readiness_vs_same_day_load',
            title='Preparación diaria vs carga ejecutada ese mismo día',
            question='¿Entreno más cuando realmente estoy mejor preparado?',
            why_it_matters='Verifica si tus decisiones de intensidad siguen tus señales de recuperación.',
            x_label='Training Readiness (pts)',
            y_label='Carga del mismo día (u)',
            x_unit='pts',
            y_unit='u',
            aggregation_window='diario (mismo día)',
            source_type='mixed',
            source_name='Garmin Training Readiness + carga derivada diaria',
            normalization_note='Si falta readiness Garmin en un día, ese día no entra en el cruce.',
            points=readiness_vs_load,
        ),
    ]

    return CorrelationsResponse(charts=charts)


def get_timeline(
    session: Session,
    user_id: str = 'default-user',
    start_date: date | None = None,
    end_date: date | None = None,
) -> TimelineResponse:
    start, end = _default_dates(start_date, end_date, fallback_days=60)

    rows = session.exec(
        select(TimelineEvent)
        .where(
            TimelineEvent.user_id == user_id,
            TimelineEvent.event_time >= datetime.combine(start, datetime.min.time()),
            TimelineEvent.event_time <= datetime.combine(end, datetime.max.time()),
        )
        .order_by(TimelineEvent.event_time.desc())
        .limit(400)
    ).all()

    events = [
        TimelineEventResponse(
            id=row.id or 0,
            timestamp=row.event_time,
            type=row.event_type,
            title=_localize_timeline_title(row.title),
            description=_localize_timeline_description(row.description),
            tags=row.tags or [],
        )
        for row in rows
    ]

    return TimelineResponse(events=events)
