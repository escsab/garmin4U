'use client';

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { Card } from '@/components/ui/Card';
import { SourceBadge } from '@/components/ui/SourceBadge';
import { SeriesMeta, SourceType } from '@/lib/types';

type Point = { date: string; value: number | null };

function formatDateLabel(dateStr: string, granularity: SeriesMeta['granularity'] | undefined): string {
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return dateStr;

  if (granularity === 'weekly') {
    return `Sem ${new Intl.DateTimeFormat('es-ES', { day: '2-digit', month: 'short' }).format(d)}`;
  }

  if (granularity === 'rolling') {
    return new Intl.DateTimeFormat('es-ES', { day: '2-digit', month: 'short' }).format(d);
  }

  return new Intl.DateTimeFormat('es-ES', { day: '2-digit', month: '2-digit' }).format(d);
}

function formatNumber(
  value: number | string | Array<number | string>,
  unit: string | null | undefined,
): string {
  if (Array.isArray(value)) {
    const first = value[0];
    return first === undefined ? '-' : formatNumber(first, unit);
  }
  if (typeof value === 'number') {
    const formatted = value.toLocaleString('es-ES', { maximumFractionDigits: 2 });
    return unit ? `${formatted} ${unit}` : formatted;
  }
  return String(value);
}

function formatMinutesAsHm(
  value: number,
  mode: 'compact' | 'full' = 'full',
): string {
  const totalMinutes = Math.max(0, Math.round(value));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (mode === 'compact') {
    return `${hours}h ${String(minutes).padStart(2, '0')}m`;
  }
  return `${hours} h ${String(minutes).padStart(2, '0')} min`;
}

function isSleepDurationSeries(meta: SeriesMeta | undefined): boolean {
  if (!meta) return false;
  return meta.key === 'sleep_min' || meta.key === 'sleep_duration';
}

function sourceTypeFromMeta(meta: SeriesMeta | undefined): SourceType {
  return meta?.source_type || 'derived';
}

function compactTick(value: number): string {
  if (Math.abs(value) >= 1000) {
    return `${(value / 1000).toLocaleString('es-ES', { maximumFractionDigits: 1 })}k`;
  }
  return value.toLocaleString('es-ES', { maximumFractionDigits: 1 });
}

export function TimeSeriesCard({
  title,
  description,
  data,
  mode = 'line',
  color = '#41d08f',
  meta,
}: {
  title: string;
  description: string;
  data: Point[];
  mode?: 'line' | 'area' | 'bar';
  color?: string;
  meta?: SeriesMeta;
}) {
  const hasData = data.some((point) => point.value !== null && point.value !== undefined);
  const sleepDurationSeries = isSleepDurationSeries(meta);

  return (
    <Card title={title} helpText={description}>
      {meta ? (
        <div className="chart-explain">
          <div>
            <strong>Qué muestra:</strong> {meta.interpretation}
          </div>
          <div className="chart-meta-row">
            <span>Eje X: {meta.x_label}</span>
            <span>Eje Y: {meta.y_label}</span>
            <SourceBadge type={sourceTypeFromMeta(meta)} sourceName={meta.source_name} />
            <span>Fuente: {meta.source_name}</span>
          </div>
          {meta.note ? <div className="chart-note">Nota: {meta.note}</div> : null}
        </div>
      ) : null}

      <div className="chart-wrap">
        {!hasData ? (
          <div className="chart-empty">
            <p>Sin datos en el rango seleccionado.</p>
            <p>{description}</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            {mode === 'area' ? (
              <AreaChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="date"
                  tickFormatter={(value) => formatDateLabel(String(value), meta?.granularity)}
                  interval="preserveStartEnd"
                />
                <YAxis
                  tickFormatter={(value) =>
                    sleepDurationSeries ? formatMinutesAsHm(Number(value), 'compact') : compactTick(Number(value))
                  }
                  width={72}
                />
                <Tooltip
                  formatter={(value) => {
                    if (sleepDurationSeries && typeof value === 'number') {
                      return formatMinutesAsHm(value);
                    }
                    return formatNumber(value, meta?.unit);
                  }}
                  labelFormatter={(label) =>
                    `${meta?.x_label || 'Fecha'}: ${formatDateLabel(String(label), meta?.granularity)}`
                  }
                />
                <Area type="monotone" dataKey="value" stroke={color} fill={color} fillOpacity={0.22} />
              </AreaChart>
            ) : mode === 'bar' ? (
              <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="date"
                  tickFormatter={(value) => formatDateLabel(String(value), meta?.granularity)}
                  interval="preserveStartEnd"
                />
                <YAxis
                  tickFormatter={(value) =>
                    sleepDurationSeries ? formatMinutesAsHm(Number(value), 'compact') : compactTick(Number(value))
                  }
                  width={72}
                />
                <Tooltip
                  formatter={(value) => {
                    if (sleepDurationSeries && typeof value === 'number') {
                      return formatMinutesAsHm(value);
                    }
                    return formatNumber(value, meta?.unit);
                  }}
                  labelFormatter={(label) =>
                    `${meta?.x_label || 'Fecha'}: ${formatDateLabel(String(label), meta?.granularity)}`
                  }
                />
                <Bar dataKey="value" fill={color} radius={[6, 6, 0, 0]} />
              </BarChart>
            ) : (
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="date"
                  tickFormatter={(value) => formatDateLabel(String(value), meta?.granularity)}
                  interval="preserveStartEnd"
                />
                <YAxis
                  tickFormatter={(value) =>
                    sleepDurationSeries ? formatMinutesAsHm(Number(value), 'compact') : compactTick(Number(value))
                  }
                  width={72}
                />
                <Tooltip
                  formatter={(value) => {
                    if (sleepDurationSeries && typeof value === 'number') {
                      return formatMinutesAsHm(value);
                    }
                    return formatNumber(value, meta?.unit);
                  }}
                  labelFormatter={(label) =>
                    `${meta?.x_label || 'Fecha'}: ${formatDateLabel(String(label), meta?.granularity)}`
                  }
                />
                <Line type="monotone" dataKey="value" stroke={color} strokeWidth={2.4} dot={false} />
              </LineChart>
            )}
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  );
}
