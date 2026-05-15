import { AppShell } from '@/components/layout/AppShell';
import { CoachChat } from '@/components/coach/CoachChat';
import { Card } from '@/components/ui/Card';
import {
  getMicrocycle,
  getMonthAnalysis,
  getRecoveryAnalysis,
  getRecommendations,
  getStrengthAnalysis,
  getWeekAnalysis,
} from '@/lib/api';

async function loadRecommendation() {
  try {
    const [recommendation, microcycle] = await Promise.all([getRecommendations(), getMicrocycle()]);
    const [weekAnalysis, monthAnalysis, recoveryAnalysis, strengthAnalysis] = await Promise.all([
      getWeekAnalysis(),
      getMonthAnalysis(),
      getRecoveryAnalysis(),
      getStrengthAnalysis(),
    ]);
    return { recommendation, microcycle, weekAnalysis, monthAnalysis, recoveryAnalysis, strengthAnalysis };
  } catch {
    return {
      recommendation: {
        date: '',
        today: 'Motor de recomendaciones no disponible',
        tomorrow: '',
        weekly_focus: [],
        rationale: [],
      },
      microcycle: {
        generated_at: '',
        week_start: '',
        week_end: '',
        days: [],
        guardrails: [],
      },
      weekAnalysis: { title: 'Análisis semanal', observations: [], inferences: [], actions: [], uncertainty: [] },
      monthAnalysis: { title: 'Análisis mensual', observations: [], inferences: [], actions: [], uncertainty: [] },
      recoveryAnalysis: {
        title: 'Análisis de recuperación',
        observations: [],
        inferences: [],
        actions: [],
        uncertainty: [],
      },
      strengthAnalysis: {
        title: 'Análisis de fuerza',
        observations: [],
        inferences: [],
        actions: [],
        uncertainty: [],
      },
    };
  }
}

export default async function CoachPage() {
  const { recommendation, microcycle, weekAnalysis, monthAnalysis, recoveryAnalysis, strengthAnalysis } =
    await loadRecommendation();
  const analysisCards = [
    { id: 'week', label: 'Análisis semanal', report: weekAnalysis },
    { id: 'month', label: 'Análisis mensual', report: monthAnalysis },
    { id: 'recovery', label: 'Análisis de recuperación', report: recoveryAnalysis },
    { id: 'strength', label: 'Análisis de fuerza', report: strengthAnalysis },
  ];

  return (
    <AppShell
      title="Coach y recomendaciones"
      subtitle="Capa de decisión: plan diario, microciclo híbrido y chat con hechos, inferencias e incertidumbre"
    >
      <div className="grid two">
        <Card title="Plan recomendado" helpText="Se actualiza automáticamente cada día y tras una sincronización nueva.">
          <div style={{ display: 'grid', gap: 12 }}>
            <div className="kpi-label">Fecha objetivo: {recommendation.date || 'hoy'}</div>

            <div>
              <strong>Hoy</strong>
              <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>{recommendation.today}</p>
            </div>

            <div>
              <strong>Mañana</strong>
              <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>{recommendation.tomorrow}</p>
            </div>

            <div>
              <strong>Fundamento</strong>
              {recommendation.rationale.length === 0 ? (
                <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>
                  Aún no hay explicación disponible. Sincroniza datos para recalcular recomendaciones.
                </p>
              ) : (
                <ul>
                  {recommendation.rationale.map((item, index) => (
                    <li key={`rationale-${index}-${item}`}>{item}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </Card>

        <Card title="Microciclo híbrido" helpText="Sugerencia semanal para balancear running y fuerza con menor riesgo de fatiga.">
          <div style={{ display: 'grid', gap: 8 }}>
            {microcycle.days.length === 0 ? (
              <div className="insight-item">
                Aún no hay microciclo generado. Sincroniza datos para habilitar la planificación semanal.
              </div>
            ) : (
              microcycle.days.map((day) => (
                <div key={`${day.date}-${day.modality}`} className="insight-item">
                  <strong>
                    {day.date} - {day.modality}
                  </strong>
                  <p style={{ margin: '6px 0 0' }}>
                    {day.objective} ({day.intensity})
                  </p>
                  <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>{day.notes}</p>
                </div>
              ))
            )}

            {microcycle.guardrails.length > 0 ? (
              <div>
                <strong>Reglas de seguridad</strong>
                <ul>
                  {microcycle.guardrails.map((guardrail, index) => (
                    <li key={`guardrail-${index}-${guardrail}`}>{guardrail}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        </Card>
      </div>

      <div className="grid two">
        {analysisCards.map(({ id, label, report }) => (
          <Card key={id} title={label}>
            <div style={{ display: 'grid', gap: 8 }}>
              <div>
                <strong>Observado</strong>
                {report.observations.length === 0 ? (
                  <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>
                    Sin observaciones suficientes en el rango actual.
                  </p>
                ) : (
                  <ul>
                    {report.observations.map((item, index) => (
                      <li key={`${id}-obs-${index}-${item}`}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <strong>Acciones</strong>
                {report.actions.length === 0 ? (
                  <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>
                    Sin acciones concretas por falta de datos suficientes.
                  </p>
                ) : (
                  <ul>
                    {report.actions.map((item, index) => (
                      <li key={`${id}-act-${index}-${item}`}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Card title="Chat del coach" helpText="El asistente responde con datos reales y separa hechos de inferencias.">
        <CoachChat />
      </Card>
    </AppShell>
  );
}
