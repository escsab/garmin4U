import { AppShell } from '@/components/layout/AppShell';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { TimeSeriesCard } from '@/components/charts/TimeSeriesCard';
import { InsightsPanel } from '@/components/dashboards/InsightsPanel';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { getHealthDashboard } from '@/lib/api';
import { seriesHasValues } from '@/lib/series';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getHealthDashboard(startDate, endDate);
  } catch {
    return { metrics: {}, baselines: {}, anomalies: [], metric_meta: {} };
  }
}

function formatMinutesAsHm(value: number): string {
  const totalMinutes = Math.max(0, Math.round(value));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return `${hours} h ${String(minutes).padStart(2, '0')} min`;
}

export default async function HealthPage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);

  const chartConfigs: Array<{
    key: string;
    title: string;
    description: string;
    color: string;
    mode?: 'line' | 'area' | 'bar';
  }> = [
    {
      key: 'resting_hr',
      title: 'Frecuencia cardíaca en reposo',
      description: 'Valor directo Garmin. Una subida sostenida puede indicar fatiga o recuperación insuficiente.',
      color: '#ef7378',
    },
    {
      key: 'hrv',
      title: 'HRV',
      description: 'Valor directo Garmin. Suele bajar con fatiga/estrés y subir con mejor recuperación.',
      color: '#41d08f',
    },
    {
      key: 'sleep_min',
      title: 'Duración del sueño',
      description: 'Valor directo Garmin Sleep. Base crítica para ajustar carga y recuperar.',
      color: '#50b5ff',
      mode: 'area',
    },
    {
      key: 'stress',
      title: 'Estrés diario',
      description: 'Valor directo Garmin Health. Estrés alto mantenido suele impactar rendimiento.',
      color: '#f4b350',
    },
    {
      key: 'body_battery_high',
      title: 'Body Battery (máximo)',
      description: 'Valor directo Garmin. Útil para decidir si conviene apretar o descargar.',
      color: '#86e5ff',
    },
    {
      key: 'steps',
      title: 'Pasos diarios',
      description: 'Actividad general del día. Aporta contexto de carga no planificada.',
      color: '#41d08f',
      mode: 'bar',
    },
  ];

  const visibleCharts = chartConfigs.filter((chart) => seriesHasValues(data.metrics[chart.key] || []));
  const hasAnyData = visibleCharts.length > 0;

  const baselineLabelMap: Record<string, string> = {
    resting_hr: 'FC en reposo',
    hrv: 'HRV',
    stress: 'Estrés',
    steps: 'Pasos',
    weight_kg: 'Peso (kg)',
    body_battery_high: 'Body Battery (máximo)',
    sleep_min: 'Sueño (h:min)',
    sleep_score: 'Puntuación de sueño',
  };
  const baselineEntries = Object.entries(data.baselines).filter(([, value]) => value !== null && value !== undefined);

  return (
    <AppShell title="Salud y recuperación" subtitle="Sueño, HRV, estrés y señales fisiológicas para decidir carga">
      <DateRangeControls />

      {!hasAnyData ? (
        <EmptyState
          title="Aún no hay datos de salud"
          message="Ejecuta la sincronización de Garmin para poblar sueño, HRV, estrés y recuperación."
        />
      ) : null}

      {hasAnyData ? (
        <>
          <div className="grid two">
            {visibleCharts.map((chart) => (
              <TimeSeriesCard
                key={chart.key}
                title={data.metric_meta[chart.key]?.title || chart.title}
                description={data.metric_meta[chart.key]?.interpretation || chart.description}
                data={data.metrics[chart.key] || []}
                mode={chart.mode}
                color={chart.color}
                meta={data.metric_meta[chart.key]}
              />
            ))}
          </div>

          <div className="grid two">
            <InsightsPanel insights={data.anomalies} title="Anomalías detectadas" />
            <Card title="Líneas base personales" helpText="Promedios de referencia para detectar desvíos relevantes.">
              {baselineEntries.length === 0 ? (
                <div className="insight-item">Aún no hay suficiente histórico para calcular líneas base fiables.</div>
              ) : (
                <div className="grid three">
                  {baselineEntries.map(([key, value]) => (
                    <div key={key}>
                      <div className="kpi-label">{baselineLabelMap[key] || key}</div>
                      <div className="kpi-value" style={{ fontSize: 20 }}>
                        {key === 'sleep_min' && typeof value === 'number' ? formatMinutesAsHm(value) : value}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </>
      ) : null}
    </AppShell>
  );
}
