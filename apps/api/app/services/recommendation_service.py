from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import mean

from sqlmodel import Session, select

from app.models.entities import (
    CoachRecommendation,
    DailyHealth,
    DerivedMetric,
    SleepSummary,
    TimelineEvent,
    TrainingReadiness,
)
from app.schemas.domain import MicrocycleDay, MicrocycleResponse, RecommendationResponse


def _latest_or_none(values: list[float | int | None]) -> float | int | None:
    filtered = [value for value in values if value is not None]
    return filtered[-1] if filtered else None


def build_recommendation(session: Session, user_id: str = 'default-user') -> RecommendationResponse:
    today = date.today()

    readiness = session.exec(
        select(TrainingReadiness)
        .where(TrainingReadiness.user_id == user_id, TrainingReadiness.date <= today)
        .order_by(TrainingReadiness.date.desc())
        .limit(1)
    ).first()

    recent_sleep = session.exec(
        select(SleepSummary)
        .where(SleepSummary.user_id == user_id, SleepSummary.date >= today - timedelta(days=6), SleepSummary.date <= today)
        .order_by(SleepSummary.date)
    ).all()

    recent_rhr = session.exec(
        select(DailyHealth)
        .where(DailyHealth.user_id == user_id, DailyHealth.date >= today - timedelta(days=6), DailyHealth.date <= today)
        .order_by(DailyHealth.date)
    ).all()

    recent_load = session.exec(
        select(DerivedMetric)
        .where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'total_load',
            DerivedMetric.window == 'daily',
            DerivedMetric.date >= today - timedelta(days=6),
            DerivedMetric.date <= today,
        )
        .order_by(DerivedMetric.date)
    ).all()

    ratio = session.exec(
        select(DerivedMetric)
        .where(
            DerivedMetric.user_id == user_id,
            DerivedMetric.metric_key == 'acute_chronic_ratio',
            DerivedMetric.window == 'rolling',
            DerivedMetric.date == today,
        )
    ).first()

    sleep_avg = mean([row.sleep_duration_min or 0 for row in recent_sleep]) if recent_sleep else 0
    rhr_latest = _latest_or_none([row.resting_hr for row in recent_rhr])
    load_avg = mean([row.metric_value for row in recent_load]) if recent_load else 0

    readiness_score = readiness.readiness_score if readiness and readiness.readiness_score is not None else 60
    ratio_value = ratio.metric_value if ratio else 1.0

    rationale: list[str] = []

    if readiness_score < 45 or ratio_value > 1.45 or sleep_avg < 380:
        today_text = (
            'Día enfocado en recuperación: 30-45 minutos de trabajo aeróbico fácil (Zona 1-2), '
            'movilidad y sin series de fuerza de alta carga.'
        )
        tomorrow_text = (
            'Si mejoran el sueño y la preparación, realiza una sesión moderada de fuerza '
            '(banca + tracción + accesorio de tren inferior) con 2-3 repeticiones en recámara.'
        )
        weekly_focus = [
            'Reduce la carga semanal un 20-30%.',
            'Mantén solo una sesión de calidad en running si la preparación > 65 ese día.',
            'Prioriza ampliar el sueño y hábitos de recuperación de bajo estrés.',
        ]
        rationale.append('Las señales de preparación/recuperación indican riesgo elevado de fatiga.')
    elif readiness_score >= 70 and ratio_value <= 1.2 and sleep_avg >= 410:
        today_text = (
            'Día de calidad: elige sesión de umbral en running o '
            'fuerza pesada de tren inferior, pero evita apilar ambas con alta intensidad.'
        )
        tomorrow_text = (
            'Pasa a la modalidad opuesta con intensidad moderada para mantener '
            'el equilibrio híbrido y evitar interferencia.'
        )
        weekly_focus = [
            '2 estímulos de calidad en running y 2-3 sesiones de fuerza.',
            'Protege días suaves entre estrés neural alto y estrés metabólico alto.',
            'Mantén la progresión con incrementos conservadores de volumen.',
        ]
        rationale.append('La recuperación y la distribución de carga son favorables para progresar.')
    else:
        today_text = (
            'Sesión mixta moderada: carrera aeróbica corta + fuerza de tren superior '
            'a intensidad submáxima (RPE 7-8).'
        )
        tomorrow_text = (
            'O bien running suave o fuerza de tren inferior según la preparación matinal; '
            'evita series al fallo.'
        )
        weekly_focus = [
            'Mantén la carga estable con progresión pequeña (5-10%).',
            '1-2 sesiones de calidad en running y 2-3 sesiones de fuerza.',
            'Monitoriza FC en reposo y sueño para decidir cuándo meter días duros.',
        ]
        rationale.append('Las señales son mixtas; una progresión controlada es más segura que cargar de forma agresiva.')

    if isinstance(rhr_latest, (int, float)):
        rationale.append(f'Última FC en reposo: {rhr_latest} bpm.')
    rationale.append(f'Sueño medio (7d): {sleep_avg:.0f} min.')
    rationale.append(f'Carga diaria media (7d): {load_avg:.1f}.')
    rationale.append(f'Ratio agudo/crónico: {ratio_value:.2f}.')

    response = RecommendationResponse(
        date=today,
        today=today_text,
        tomorrow=tomorrow_text,
        weekly_focus=weekly_focus,
        rationale=rationale,
    )

    _persist_recommendation(session, user_id, response)
    return response


def _persist_recommendation(session: Session, user_id: str, recommendation: RecommendationResponse) -> None:
    existing = session.exec(
        select(CoachRecommendation).where(
            CoachRecommendation.user_id == user_id,
            CoachRecommendation.date == recommendation.date,
            CoachRecommendation.scope == 'day',
            CoachRecommendation.title == 'Recomendación diaria del coach',
        )
    ).first()

    details = f"Hoy: {recommendation.today}\nMañana: {recommendation.tomorrow}"
    rationale = ' | '.join(recommendation.rationale)
    payload = {
        'weekly_focus': recommendation.weekly_focus,
        'rationale': recommendation.rationale,
    }

    if existing:
        existing.details = details
        existing.rationale = rationale
        existing.payload = payload
    else:
        session.add(
            CoachRecommendation(
                user_id=user_id,
                date=recommendation.date,
                scope='day',
                title='Recomendación diaria del coach',
                details=details,
                rationale=rationale,
                payload=payload,
            )
        )
        already_timeline = session.exec(
            select(TimelineEvent).where(
                TimelineEvent.user_id == user_id,
                TimelineEvent.event_type == 'recommendation',
                TimelineEvent.title == 'Recomendación diaria del coach',
                TimelineEvent.event_time >= datetime.combine(recommendation.date, datetime.min.time()),
                TimelineEvent.event_time
                < datetime.combine(recommendation.date + timedelta(days=1), datetime.min.time()),
            )
        ).first()
        if not already_timeline:
            session.add(
                TimelineEvent(
                    user_id=user_id,
                    event_time=datetime.combine(recommendation.date, datetime.min.time()),
                    event_type='recommendation',
                    title='Recomendación diaria del coach',
                    description=recommendation.today,
                    source='coach',
                    tags=['coach', 'recommendation'],
                )
            )

    session.commit()


def build_hybrid_microcycle(session: Session, user_id: str = 'default-user') -> MicrocycleResponse:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    recommendation = build_recommendation(session, user_id=user_id)
    readiness_row = session.exec(
        select(TrainingReadiness)
        .where(TrainingReadiness.user_id == user_id, TrainingReadiness.date <= today)
        .order_by(TrainingReadiness.date.desc())
        .limit(1)
    ).first()
    readiness_score = readiness_row.readiness_score if readiness_row and readiness_row.readiness_score else 60

    heavy_allowed = readiness_score >= 68
    quality_run_allowed = readiness_score >= 62

    template = [
        ('strength', 'Progresión de fuerza (tren superior)', 'moderada-alta' if heavy_allowed else 'moderada'),
        ('running', 'Rodaje aeróbico suave', 'suave'),
        ('strength', 'Tren inferior + cadena posterior', 'alta' if heavy_allowed else 'moderada'),
        ('recovery', 'Movilidad + movimiento de baja intensidad', 'recuperación'),
        ('running', 'Sesión de calidad (tempo/intervalos)', 'alta' if quality_run_allowed else 'moderada'),
        ('strength', 'Hipertrofia accesoria + core', 'moderada'),
        ('running', 'Tirada larga suave', 'moderada'),
    ]

    days: list[MicrocycleDay] = []
    for offset, (modality, objective, intensity) in enumerate(template):
        d = week_start + timedelta(days=offset)
        notes = 'Mantén 2-3 repeticiones en recámara.' if modality == 'strength' else 'Ritmo controlado y conversacional salvo en día de calidad.'
        if modality == 'recovery':
            notes = 'Sin esfuerzos duros. Prioriza sueño y calidad de recuperación.'
        days.append(
            MicrocycleDay(
                date=d,
                modality=modality,
                objective=objective,
                intensity=intensity,
                notes=notes,
            )
        )

    guardrails = [
        'No apiles running intenso y fuerza intensa de tren inferior en días consecutivos cuando el sueño sea bajo.',
        'Si la FC en reposo sube > 3 bpm sobre la base, baja un nivel la intensidad.',
        'Si la preparación cae por debajo de 45, sustituye el día duro por recuperación.',
        'Progresa el volumen semanal como máximo un 5-10% en semanas estables.',
        f'Contexto actual de recomendación: {recommendation.today}',
    ]

    return MicrocycleResponse(
        generated_at=today,
        week_start=week_start,
        week_end=week_end,
        days=days,
        guardrails=guardrails,
    )
