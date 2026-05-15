import { AppShell } from '@/components/layout/AppShell';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { TimeSeriesCard } from '@/components/charts/TimeSeriesCard';
import { EmptyState } from '@/components/ui/EmptyState';
import { getPerformanceDashboard } from '@/lib/api';
import { seriesHasValues } from '@/lib/series';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getPerformanceDashboard(startDate, endDate);
  } catch {
    return { weekly_load: [], acute_chronic_ratio: [], consistency: [], vo2_estimate: [], metric_meta: {} };
  }
}

export default async function PerformancePage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);

  type PerformanceMetricKey = 'weekly_load' | 'acute_chronic_ratio' | 'consistency' | 'vo2_estimate';
  const chartConfigs: Array<{
    key: PerformanceMetricKey;
    title: string;
    description: string;
    color?: string;
    mode?: 'line' | 'area' | 'bar';
  }> = [
    {
      key: 'weekly_load',
      title: 'Carga semanal total',
      description: 'Métrica derivada de todas las sesiones. Permite ver progresión, picos y descargas.',
      mode: 'bar',
    },
    {
      key: 'acute_chronic_ratio',
      title: 'Ratio agudo / crónico',
      description: 'Métrica derivada: compara carga reciente vs base. Útil para controlar riesgo de sobrecarga.',
      color: '#50b5ff',
    },
    {
      key: 'consistency',
      title: 'Consistencia de entrenamiento',
      description: 'Métrica derivada: días con estímulo significativo. La consistencia sostenida suele ganar a picos aislados.',
      color: '#41d08f',
      mode: 'area',
    },
    {
      key: 'vo2_estimate',
      title: 'Tendencia estimada de VO2',
      description: 'Estimación derivada de running (ritmo/distancia). Indicio de evolución aeróbica, no prueba de laboratorio.',
      color: '#86e5ff',
    },
  ];

  const visibleCharts = chartConfigs.filter((chart) => seriesHasValues(data[chart.key]));
  const hasAnyData = visibleCharts.length > 0;

  return (
    <AppShell title="Rendimiento" subtitle="Gestión de carga, consistencia y progresión aeróbica">
      <DateRangeControls />

      {!hasAnyData ? (
        <EmptyState
          title="Aún no hay datos de rendimiento"
          message="Ejecuta la sincronización de Garmin para generar señales de carga, consistencia y VO2 estimado."
        />
      ) : null}

      {hasAnyData ? (
        <div className="grid two">
          {visibleCharts.map((chart) => (
            <TimeSeriesCard
              key={chart.key}
              title={data.metric_meta[chart.key]?.title || chart.title}
              description={data.metric_meta[chart.key]?.interpretation || chart.description}
              data={data[chart.key]}
              mode={chart.mode}
              color={chart.color}
              meta={data.metric_meta[chart.key]}
            />
          ))}
        </div>
      ) : null}
    </AppShell>
  );
}
