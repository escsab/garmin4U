import { AppShell } from '@/components/layout/AppShell';
import { ScatterCard } from '@/components/charts/ScatterCard';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { getCorrelations } from '@/lib/api';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getCorrelations(startDate, endDate);
  } catch {
    return { charts: [] };
  }
}

export default async function CorrelationsPage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);
  const visibleCharts = data.charts.filter((chart) => chart.points.length > 0);
  const hasAnyData = visibleCharts.length > 0;

  return (
    <AppShell
      title="Correlaciones e insights"
      subtitle="Relaciones prácticas entre recuperación, carga y calidad de entrenamiento"
    >
      <DateRangeControls />

      <Card
        title="Cómo leer esta sección"
        helpText="Solo se muestran cruces con lógica deportiva explícita y unidades comparables."
      >
        <div style={{ color: 'var(--text-muted)', display: 'grid', gap: 8 }}>
          <div>
            Cada gráfica responde una pregunta concreta. Si no hay suficientes datos comparables en el periodo,
            se oculta para evitar conclusiones falsas.
          </div>
          <div className="chart-meta-row">
            <span>1 punto = 1 periodo agregado</span>
            <span>Ejes siempre con unidad explícita</span>
            <span>Directo vs derivado visible en cada tarjeta</span>
          </div>
        </div>
      </Card>

      {!hasAnyData ? (
        <EmptyState
          title="Aún no hay datos de correlación"
          message="Las correlaciones aparecen cuando existe histórico suficiente y comparable en las ventanas definidas."
        />
      ) : null}

      {hasAnyData ? (
        <div className="grid two">
          {visibleCharts.map((chart) => (
            <ScatterCard
              key={`corr-${chart.key}`}
              title={chart.title}
              description={`${chart.question} ${chart.why_it_matters}`}
              question={chart.question}
              whyItMatters={chart.why_it_matters}
              data={chart.points}
              xLabel={chart.x_label}
              yLabel={chart.y_label}
              xUnit={chart.x_unit}
              yUnit={chart.y_unit}
              sourceType={chart.source_type}
              sourceName={chart.source_name}
              aggregationWindow={chart.aggregation_window}
              normalizationNote={chart.normalization_note}
            />
          ))}
        </div>
      ) : null}
    </AppShell>
  );
}
