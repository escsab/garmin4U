import { AppShell } from '@/components/layout/AppShell';
import { TodaySyncAction } from '@/components/dashboards/TodaySyncAction';
import { TimeSeriesCard } from '@/components/charts/TimeSeriesCard';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { SourceBadge } from '@/components/ui/SourceBadge';
import { getPerformanceDashboard, getTodayDashboard } from '@/lib/api';
import { seriesHasValues } from '@/lib/series';

async function loadData() {
  try {
    const [today, performance] = await Promise.all([getTodayDashboard(), getPerformanceDashboard()]);
    return { today, performance };
  } catch {
    return {
      today: {
        date: new Date().toISOString().slice(0, 10),
        display_date: new Date().toISOString().slice(0, 10),
        is_fallback: false,
        fallback_reason: null,
        has_today_data: false,
        today_data_completeness_pct: 0,
        today_available_signals: 0,
        total_signals: 7,
        status_summary: 'Sin datos de hoy',
        key_message: 'No se pudo cargar el panel diario.',
        data_completeness_pct: 0,
        last_sync_at: null,
        last_sync_status: null,
        signals: [],
        workout: {
          session_type: 'No disponible',
          objective: 'Sin datos suficientes para proponer entreno.',
          intensity_guidance: 'Sin recomendación por error de carga.',
          rationale: [],
          certainty: 'suggestion' as const,
          confidence: 'low' as const,
          note: 'Revisa conexión API.',
        },
      },
      performance: {
        weekly_load: [],
        acute_chronic_ratio: [],
        consistency: [],
        vo2_estimate: [],
        metric_meta: {},
      },
    };
  }
}

function formatSyncDate(value: string | null): string {
  if (!value) return 'Sin sincronización registrada';
  return new Date(value).toLocaleString('es-ES');
}

function statusToText(status: string | null): string {
  if (!status) return 'desconocido';
  if (status === 'ok') return 'correcta';
  if (status === 'error') return 'con error';
  if (status === 'partial') return 'parcial';
  return status;
}

export default async function TodayPage() {
  const { today, performance } = await loadData();
  const totalSignals = today.total_signals || today.signals.length || 7;
  const displayedSignals = today.signals.filter((signal) => signal.value !== null && signal.value !== undefined).length;
  const requestedDateText = new Date(today.date).toLocaleDateString('es-ES');
  const displayDateText = new Date(today.display_date).toLocaleDateString('es-ES');
  const isShowingHistoricalDay = today.display_date !== today.date;

  type TodayTrendKey = 'weekly_load' | 'acute_chronic_ratio';
  const trendCards: Array<{
    key: TodayTrendKey;
    title: string;
    description: string;
    mode: 'line' | 'bar' | 'area';
    color: string;
  }> = [
    {
      key: 'weekly_load',
      title: 'Carga semanal acumulada',
      description: 'Métrica derivada. Aporta contexto de volumen para interpretar el estado diario y el entreno sugerido.',
      mode: 'bar',
      color: '#50b5ff',
    },
    {
      key: 'acute_chronic_ratio',
      title: 'Ratio agudo/crónico de carga',
      description: 'Métrica derivada. Señala si la carga reciente está creciendo demasiado rápido frente a tu base.',
      mode: 'line',
      color: '#ffd166',
    },
  ];
  const visibleTrendCards = trendCards.filter((card) => seriesHasValues(performance[card.key]));

  return (
    <AppShell
      title="Hoy"
      subtitle="Entrada diaria: recuperación, señales de fatiga y propuesta de entreno con trazabilidad de datos"
    >
      <div className="grid two">
        <Card title="Estado global del día" helpText="Resumen operativo para decidir intensidad y tipo de sesión hoy.">
          <div style={{ display: 'grid', gap: 10 }}>
            <div className="kpi-value" style={{ fontSize: 36 }}>
              {today.status_summary}
            </div>
            <p style={{ margin: 0, color: 'var(--text-muted)' }}>{today.key_message}</p>

            <div className="chart-meta-row">
              <span>Día solicitado: {requestedDateText}</span>
              <span>Día mostrado: {displayDateText}</span>
              <span>
                Completitud del día mostrado: {today.data_completeness_pct}% ({displayedSignals}/{totalSignals})
              </span>
              <span>
                Completitud de hoy real: {today.today_data_completeness_pct}% ({today.today_available_signals}/{totalSignals})
              </span>
              <span>
                Última sync técnica: {formatSyncDate(today.last_sync_at)} ({statusToText(today.last_sync_status)})
              </span>
            </div>

            {isShowingHistoricalDay ? (
              <div className="sync-feedback warning">
                Garmin todavía no expone un día de hoy cerrado. Se usa automáticamente el último día útil ({displayDateText}).
              </div>
            ) : null}

            <TodaySyncAction todayDate={today.date} />
          </div>
        </Card>

        <Card
          title="Entrenamiento propuesto"
          helpText="La recomendación combina señales directas de Garmin y métricas derivadas de carga."
        >
          <div style={{ display: 'grid', gap: 10 }}>
            <div className="chart-meta-row">
              <span>
                <strong>Tipo:</strong> {today.workout.session_type}
              </span>
              <span className={`badge ${today.workout.certainty === 'firm' ? 'good' : 'warning'}`}>
                {today.workout.certainty === 'firm' ? 'recomendación firme' : 'sugerencia'}
              </span>
              <span
                className={`badge ${
                  today.workout.confidence === 'high'
                    ? 'good'
                    : today.workout.confidence === 'medium'
                      ? 'warning'
                      : 'neutral'
                }`}
              >
                confianza{' '}
                {today.workout.confidence === 'high'
                  ? 'alta'
                  : today.workout.confidence === 'medium'
                    ? 'media'
                    : 'baja'}
              </span>
            </div>

            <div>
              <strong>Objetivo de la sesión</strong>
              <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>{today.workout.objective}</p>
            </div>

            <div>
              <strong>Guía de intensidad</strong>
              <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>{today.workout.intensity_guidance}</p>
            </div>

            <div>
              <strong>Razonamiento</strong>
              {today.workout.rationale.length === 0 ? (
                <p style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>
                  No hay suficiente dato para justificar con más precisión.
                </p>
              ) : (
                <ul style={{ margin: '6px 0 0', color: 'var(--text-muted)' }}>
                  {today.workout.rationale.map((item, index) => (
                    <li key={`today-rationale-${index}-${item}`}>{item}</li>
                  ))}
                </ul>
              )}
            </div>

            {today.workout.note ? <div className="chart-note">{today.workout.note}</div> : null}
          </div>
        </Card>
      </div>

      {today.signals.length === 0 ? (
        <EmptyState
          title="Aún no hay señales diarias"
          message="Sincroniza Garmin para cargar sueño, recuperación, estrés, pasos y resto de señales del panel diario."
        />
      ) : (
        <div className="grid three">
          {today.signals.map((signal) => (
            <Card key={signal.key} title={signal.label}>
              <div style={{ display: 'grid', gap: 8 }}>
                <div className="kpi-value" style={{ fontSize: 28 }}>
                  {signal.value ?? 'n/d'} {signal.unit ? <span className="kpi-unit">{signal.unit}</span> : null}
                </div>

                <div className="chart-meta-row">
                  <span className={`badge ${signal.status}`}>
                    {signal.status === 'good'
                      ? 'favorable'
                      : signal.status === 'warning'
                        ? 'vigilancia'
                        : signal.status === 'risk'
                          ? 'riesgo'
                          : 'neutral'}
                  </span>
                  <SourceBadge type={signal.source_type} sourceName={signal.source_name} />
                </div>

                <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>{signal.source_name}</div>
                {signal.note ? <div className="chart-note">{signal.note}</div> : null}
              </div>
            </Card>
          ))}
        </div>
      )}

      {visibleTrendCards.length > 0 ? (
        <div className="grid two">
          {visibleTrendCards.map((chart) => (
            <TimeSeriesCard
              key={chart.key}
              title={chart.title}
              description={chart.description}
              data={performance[chart.key]}
              mode={chart.mode}
              color={chart.color}
              meta={performance.metric_meta[chart.key]}
            />
          ))}
        </div>
      ) : null}
    </AppShell>
  );
}
