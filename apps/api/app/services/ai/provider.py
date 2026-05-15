from __future__ import annotations

import json

from openai import OpenAI

from app.core.config import get_settings


class AIProvider:
    def generate_structured_coach_response(self, context: dict) -> dict:
        raise NotImplementedError


class MockAIProvider(AIProvider):
    def generate_structured_coach_response(self, context: dict) -> dict:
        seven = context.get('window_7d', {})
        thirty = context.get('window_30d', {})
        readiness = context.get('readiness', {})

        observed = [
            f"Distancia de running 7d: {seven.get('running', {}).get('run_distance_km', 0)} km",
            f"Volumen de fuerza 7d: {seven.get('strength', {}).get('strength_volume_kg', 0)} kg",
            f"Sueño medio 7d: {seven.get('sleep_avg_min', 'n/d')} min",
            f"Última puntuación de preparación: {readiness.get('latest_score', 'n/d')}",
        ]

        inferred: list[str] = []
        recommendations: list[str] = []
        uncertainty: list[str] = []

        ratio = readiness.get('acute_chronic_ratio')
        sleep = seven.get('sleep_avg_min')
        run_7 = seven.get('running', {}).get('run_distance_km', 0)
        run_30 = thirty.get('running', {}).get('run_distance_km', 0)

        if ratio is None:
            uncertainty.append('El ratio agudo/crónico no está disponible; la estimación de riesgo de fatiga tiene menor confianza.')

        if sleep is None:
            uncertainty.append('Los datos recientes de sueño están incompletos.')

        if isinstance(ratio, (int, float)) and ratio > 1.4:
            inferred.append('La carga reciente es agresiva frente a la línea base.')
            recommendations.append('Reduce intensidad durante 24-48h y prioriza trabajo aeróbico suave y extensión de sueño.')
        else:
            inferred.append('La carga está dentro de un rango de progresión aceptable.')

        if isinstance(sleep, (int, float)) and sleep < 390:
            inferred.append('La deuda de recuperación probablemente está afectando la calidad de adaptación.')
            recommendations.append('Separa sesiones duras y evita trabajo al fallo hasta que mejore el sueño.')

        if run_30 > 0 and run_7 > 0:
            weekly_projection = run_7 * 4
            if weekly_projection > run_30 * 1.25:
                inferred.append('El volumen de running puede estar subiendo demasiado rápido.')
                recommendations.append('Limita el crecimiento semanal de distancia a ~5-10% para sostenibilidad.')

        if not recommendations:
            recommendations.append('Mantén el reparto híbrido actual y progresa una variable cada vez (volumen o intensidad).')

        return {
            'observed_facts': observed,
            'inferred_points': inferred,
            'recommendations': recommendations,
            'uncertainty': uncertainty,
            'answer': (
                'Los datos observados sugieren una progresión manejable, con atención a marcadores de recuperación. '
                'Usa la lista de recomendaciones como base de decisión para tus próximas 2-3 sesiones.'
            ),
        }


class OpenAIProvider(AIProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    def generate_structured_coach_response(self, context: dict) -> dict:
        prompt = (
            'Eres un coach híbrido (fuerza + running) estricto y basado en evidencia. '
            'Usa SOLO hechos del contexto. Si hay incertidumbre, indícala explícitamente. '
            'Responde SIEMPRE en español. '
            'Devuelve JSON con claves: answer, observed_facts, inferred_points, recommendations, uncertainty.\n\n'
            f'Context JSON:\n{json.dumps(context, ensure_ascii=True)}'
        )

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            text={'format': {'type': 'json_object'}},
        )

        output_text = response.output_text
        parsed = json.loads(output_text)

        return {
            'answer': parsed.get('answer', ''),
            'observed_facts': parsed.get('observed_facts', []),
            'inferred_points': parsed.get('inferred_points', []),
            'recommendations': parsed.get('recommendations', []),
            'uncertainty': parsed.get('uncertainty', []),
        }


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    if settings.ai_provider == 'openai' and settings.openai_api_key:
        return OpenAIProvider()
    return MockAIProvider()
