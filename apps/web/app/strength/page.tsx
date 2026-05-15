import { AppShell } from '@/components/layout/AppShell';
import { TimeSeriesCard } from '@/components/charts/TimeSeriesCard';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { StrengthImportPanel } from '@/components/dashboards/StrengthImportPanel';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { SourceBadge } from '@/components/ui/SourceBadge';
import { getStrengthDashboard } from '@/lib/api';
import { seriesHasValues } from '@/lib/series';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getStrengthDashboard(startDate, endDate);
  } catch {
    return {
      weekly_volume_kg: [],
      weekly_sessions: [],
      key_exercises: [],
      metric_meta: {},
      provenance: { primary_source: 'mixed', source_summaries: [], notes: [] },
    };
  }
}

function exerciseLabel(value: string): string {
  return value
    .split(' ')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

export default async function StrengthPage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);
  const hasAnyData = [data.weekly_volume_kg, data.weekly_sessions].some((series) => seriesHasValues(series));
  const keyExercisesWithData = data.key_exercises.filter(
    (exercise) => seriesHasValues(exercise.volume) || seriesHasValues(exercise.best_estimated_1rm),
  );
  const hasExerciseData = keyExercisesWithData.length > 0;

  return (
    <AppShell
      title="Fuerza"
      subtitle="Progresión por ejercicio con procedencia explícita y métricas derivadas trazables"
    >
      <DateRangeControls />

      <Card
        title="Trazabilidad de datos de fuerza"
        helpText="No se muestran cargas inventadas. Aquí se explica el origen real de cada métrica del panel."
      >
        <div style={{ display: 'grid', gap: 10 }}>
          <div className="chart-meta-row">
            <span>Fuente principal: {data.provenance.primary_source}</span>
            <SourceBadge type="imported" sourceName="Sesiones de fuerza registradas por importación o carga manual" />
          </div>

          {data.provenance.source_summaries.length === 0 ? (
            <div className="insight-item">No hay sesiones de fuerza registradas todavía.</div>
          ) : (
            <div className="grid three">
              {data.provenance.source_summaries.map((item) => (
                <div key={`strength-source-${item.source}`} className="insight-item">
                  <strong>{item.source}</strong>
                  <div style={{ marginTop: 6, color: 'var(--text-muted)' }}>
                    {item.sessions} sesiones · {item.sets} series
                  </div>
                </div>
              ))}
            </div>
          )}

          {data.provenance.notes.length > 0 ? (
            <ul style={{ margin: 0, color: 'var(--text-muted)' }}>
              {data.provenance.notes.map((note, index) => (
                <li key={`strength-note-${index}-${note}`}>{note}</li>
              ))}
            </ul>
          ) : null}
        </div>
      </Card>

      {!hasAnyData && !hasExerciseData ? (
        <EmptyState
          title="Aún no hay datos de fuerza"
          message="Importa registros en CSV/JSON o carga sesiones manuales para activar análisis de volumen, frecuencia y progresión."
        />
      ) : null}

      {hasAnyData ? (
        <div className="grid two">
          <TimeSeriesCard
            title={data.metric_meta.weekly_volume_kg?.title || 'Volumen semanal total de fuerza (kg)'}
            description={
              data.metric_meta.weekly_volume_kg?.interpretation ||
              'Métrica derivada: suma de carga movida por semana. Útil para controlar estímulo acumulado.'
            }
            data={data.weekly_volume_kg}
            mode="bar"
            meta={data.metric_meta.weekly_volume_kg}
          />
          <TimeSeriesCard
            title={data.metric_meta.weekly_sessions?.title || 'Frecuencia semanal de fuerza'}
            description={
              data.metric_meta.weekly_sessions?.interpretation ||
              'Métrica derivada: número de sesiones de fuerza por semana. Ayuda a controlar consistencia.'
            }
            data={data.weekly_sessions}
            color="#50b5ff"
            meta={data.metric_meta.weekly_sessions}
          />
        </div>
      ) : null}

      {hasExerciseData ? (
        <div className="grid two">
          {keyExercisesWithData.map((exercise) => (
            <Card key={exercise.exercise} title={exerciseLabel(exercise.exercise)}>
              <div className="grid two">
                <TimeSeriesCard
                  title="Volumen del ejercicio"
                  description={
                    data.metric_meta.exercise_volume?.interpretation ||
                    `Métrica derivada por sesión para ${exercise.exercise}. Identifica bloques de acumulación o caída.`
                  }
                  data={exercise.volume}
                  mode="bar"
                  color="#41d08f"
                  meta={data.metric_meta.exercise_volume}
                />
                <TimeSeriesCard
                  title="Mejor 1RM estimado"
                  description={
                    data.metric_meta.exercise_best_estimated_1rm?.interpretation ||
                    `Estimación Epley para ${exercise.exercise}. Señala tendencia, no sustituye test real de 1RM.`
                  }
                  data={exercise.best_estimated_1rm}
                  color="#f4b350"
                  meta={data.metric_meta.exercise_best_estimated_1rm}
                />
              </div>
            </Card>
          ))}
        </div>
      ) : hasAnyData ? (
        <EmptyState
          title="Aún no hay ejercicios con histórico suficiente"
          message="Importa más sesiones para habilitar análisis por ejercicio y detección de estancamientos."
        />
      ) : null}

      <StrengthImportPanel />
    </AppShell>
  );
}
