import { AppShell } from '@/components/layout/AppShell';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { TimeSeriesCard } from '@/components/charts/TimeSeriesCard';
import { EmptyState } from '@/components/ui/EmptyState';
import { getRunningDashboard } from '@/lib/api';
import { seriesHasValues } from '@/lib/series';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getRunningDashboard(startDate, endDate);
  } catch {
    return {
      weekly_distance_km: [],
      pace_trend_min_per_km: [],
      hr_trend: [],
      long_run_distance_km: [],
      quality_sessions: [],
      metric_meta: {},
    };
  }
}

export default async function RunningPage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);

  type RunningMetricKey =
    | 'weekly_distance_km'
    | 'pace_trend_min_per_km'
    | 'hr_trend'
    | 'long_run_distance_km'
    | 'quality_sessions';
  const chartConfigs: Array<{
    key: RunningMetricKey;
    title: string;
    description: string;
    color?: string;
    mode?: 'line' | 'area' | 'bar';
  }> = [
    {
      key: 'weekly_distance_km',
      title: 'Distancia semanal',
      description: 'Métrica derivada. Kilómetros acumulados por semana para monitorizar progresión de volumen.',
      mode: 'bar',
    },
    {
      key: 'pace_trend_min_per_km',
      title: 'Tendencia de ritmo',
      description: 'Métrica derivada de sesiones Garmin. Evalúa eficiencia junto a frecuencia cardíaca.',
      color: '#50b5ff',
    },
    {
      key: 'hr_trend',
      title: 'Tendencia de frecuencia cardíaca',
      description: 'Valor directo de actividades Garmin. Interpretar siempre junto al ritmo y tipo de sesión.',
      color: '#ef7378',
    },
    {
      key: 'long_run_distance_km',
      title: 'Progresión de tirada larga',
      description: 'Métrica derivada semanal: distancia de la tirada más larga de cada semana.',
      mode: 'area',
      color: '#41d08f',
    },
    {
      key: 'quality_sessions',
      title: 'Sesiones de calidad por semana',
      description: 'Métrica derivada: cuenta de sesiones intensas para vigilar el equilibrio carga-recuperación.',
      mode: 'bar',
      color: '#f4b350',
    },
  ];

  const visibleCharts = chartConfigs.filter((chart) => seriesHasValues(data[chart.key]));
  const hasAnyData = visibleCharts.length > 0;

  return (
    <AppShell title="Running" subtitle="Volumen, ritmo, intensidad y señales de eficiencia/fatiga">
      <DateRangeControls />

      {!hasAnyData ? (
        <EmptyState
          title="Aún no hay datos de running"
          message="Sincroniza actividades de Garmin para habilitar análisis de distancia, ritmo y sesiones de calidad."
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
