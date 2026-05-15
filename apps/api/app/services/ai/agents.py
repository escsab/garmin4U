from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from statistics import mean

from sqlmodel import Session, select

from app.models.entities import (
    Activity,
    DerivedMetric,
    SleepSummary,
    StrengthSession,
    StrengthSet,
    TrainingReadiness,
)
from app.services.ai.provider import get_ai_provider
from app.services.ai.retrieval import build_retrieval_context
from app.services.recommendation_service import build_recommendation


@dataclass
class AgentReport:
    title: str
    observations: list[str]
    inferences: list[str]
    actions: list[str]
    uncertainty: list[str]


class HistoricalAnalysisAgent:
    def summarize_period(self, session: Session, user_id: str, start: date, end: date) -> AgentReport:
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
        load = session.exec(
            select(DerivedMetric).where(
                DerivedMetric.user_id == user_id,
                DerivedMetric.metric_key == 'total_load',
                DerivedMetric.window == 'daily',
                DerivedMetric.date >= start,
                DerivedMetric.date <= end,
            )
        ).all()
        strength_sessions = session.exec(
            select(StrengthSession).where(
                StrengthSession.user_id == user_id,
                StrengthSession.session_date >= start,
                StrengthSession.session_date <= end,
            )
        ).all()

        total_run_km = sum((row.distance_m or 0) / 1000 for row in runs)
        total_load = sum(row.metric_value for row in load)
        observations = [
            f'Sesiones de running: {len(runs)}',
            f'Distancia de running: {total_run_km:.1f} km',
            f'Sesiones de fuerza: {len(strength_sessions)}',
            f'Carga modelada total: {total_load:.1f}',
        ]

        inferences = []
        actions = []
        uncertainty = []

        if len(runs) == 0 and len(strength_sessions) == 0:
            uncertainty.append('No se encontraron sesiones de entrenamiento en el periodo seleccionado.')
        else:
            if len(runs) >= 3 and len(strength_sessions) >= 2:
                inferences.append('En este periodo hay equilibrio híbrido entre fuerza y running.')
            else:
                inferences.append('El balance de modalidades está sesgado y puede limitar tu progresión híbrida.')

            if total_load > 750:
                actions.append('Programa al menos un día explícito de recuperación en el próximo microciclo.')
            else:
                actions.append('Progresa la carga semanal de forma conservadora y mantén consistencia.')

        return AgentReport(
            title='Análisis histórico',
            observations=observations,
            inferences=inferences,
            actions=actions,
            uncertainty=uncertainty,
        )


class RecoveryReadinessAgent:
    def assess_today(self, session: Session, user_id: str) -> AgentReport:
        today = date.today()
        sleep_rows = session.exec(
            select(SleepSummary).where(
                SleepSummary.user_id == user_id,
                SleepSummary.date >= today - timedelta(days=6),
                SleepSummary.date <= today,
            )
        ).all()
        readiness = session.exec(
            select(TrainingReadiness)
            .where(TrainingReadiness.user_id == user_id)
            .order_by(TrainingReadiness.date.desc())
            .limit(1)
        ).first()

        sleep_avg = mean([row.sleep_duration_min or 0 for row in sleep_rows]) if sleep_rows else None
        readiness_score = readiness.readiness_score if readiness else None

        observations = [
            f'Sueño medio 7d: {sleep_avg:.0f} min' if sleep_avg is not None else 'Sueño medio 7d: no disponible',
            f'Última preparación: {readiness_score}' if readiness_score is not None else 'Última preparación: no disponible',
        ]

        if readiness_score is None or sleep_avg is None:
            return AgentReport(
                title='Recuperación / Preparación',
                observations=observations,
                inferences=['La confianza en la recuperación es limitada por datos incompletos.'],
                actions=['Elige intensidad conservadora y vuelve a revisar señales mañana.'],
                uncertainty=['Faltan registros de preparación o sueño.'],
            )

        if readiness_score < 45 or sleep_avg < 380:
            return AgentReport(
                title='Recuperación / Preparación',
                observations=observations,
                inferences=['El estado actual de recuperación sugiere riesgo elevado de fatiga.'],
                actions=['Baja intensidad hoy y prioriza recuperación aeróbica de bajo estrés.'],
                uncertainty=[],
            )

        if readiness_score > 70 and sleep_avg > 410:
            return AgentReport(
                title='Recuperación / Preparación',
                observations=observations,
                inferences=['El estado de recuperación permite entrenamiento de calidad.'],
                actions=['Ejecuta una sesión de calidad y protege el día siguiente con carga suave.'],
                uncertainty=[],
            )

        return AgentReport(
            title='Recuperación / Preparación',
            observations=observations,
            inferences=['El estado de recuperación es moderado.'],
            actions=['Entrena a intensidad moderada y evita esfuerzos máximos.'],
            uncertainty=[],
        )


class StrengthAnalysisAgent:
    def analyze(self, session: Session, user_id: str, lookback_days: int = 90) -> AgentReport:
        start = date.today() - timedelta(days=lookback_days)

        rows = session.exec(
            select(StrengthSession, StrengthSet)
            .join(StrengthSet, StrengthSet.session_id == StrengthSession.id)
            .where(StrengthSession.user_id == user_id, StrengthSession.session_date >= start)
        ).all()

        exercise_top_set: dict[str, list[float]] = {}
        for sess, set_row in rows:
            exercise = set_row.exercise.lower().strip()
            if not exercise:
                continue
            load = set_row.load_kg or 0
            reps = set_row.reps or 0
            est = load * (1 + reps / 30) if reps > 0 else load
            exercise_top_set.setdefault(exercise, []).append(est)

        observations: list[str] = []
        inferences: list[str] = []
        actions: list[str] = []

        for exercise, values in sorted(exercise_top_set.items())[:8]:
            if not values:
                continue
            observations.append(f'{exercise}: best est. 1RM {max(values):.1f}')
            if len(values) >= 6:
                first = mean(values[: len(values) // 2])
                second = mean(values[len(values) // 2 :])
                if second < first * 1.01:
                    inferences.append(f'{exercise} muestra señales de estancamiento.')
                    actions.append(f'Ajusta la programación de {exercise} con variación de repeticiones o carga en el próximo bloque.')

        if not observations:
            return AgentReport(
                title='Análisis de fuerza',
                observations=['No hay historial de series de fuerza en la ventana analizada.'],
                inferences=[],
                actions=['Importa o registra sesiones de fuerza antes de sacar conclusiones de progresión.'],
                uncertainty=['Datos insuficientes.'],
            )

        if not actions:
            actions.append('Continúa progresión con incrementos conservadores y monitoriza la calidad de las series clave.')

        return AgentReport(
            title='Análisis de fuerza',
            observations=observations,
            inferences=inferences,
            actions=actions,
            uncertainty=[],
        )


class HybridCoachAgent:
    def plan_next_sessions(self, session: Session, user_id: str) -> AgentReport:
        recommendation = build_recommendation(session, user_id)
        return AgentReport(
            title='Coach híbrido',
            observations=['Plan generado a partir de la carga reciente y señales de preparación.'],
            inferences=['La interferencia híbrida se gestiona alternando tipos de estrés entre sesiones.'],
            actions=[recommendation.today, recommendation.tomorrow, *recommendation.weekly_focus],
            uncertainty=[],
        )


class ConversationalCoachAgent:
    def answer(self, session: Session, user_id: str, message: str) -> dict:
        context = build_retrieval_context(session, user_id=user_id, message=message)
        provider = get_ai_provider()
        return provider.generate_structured_coach_response(context)
