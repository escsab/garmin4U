'use client';

import {
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { Card } from '@/components/ui/Card';
import { SourceBadge } from '@/components/ui/SourceBadge';
import { SourceType } from '@/lib/types';

function compactTick(value: number): string {
  if (Math.abs(value) >= 1000) {
    return `${(value / 1000).toLocaleString('es-ES', { maximumFractionDigits: 1 })}k`;
  }
  return value.toLocaleString('es-ES', { maximumFractionDigits: 1 });
}

function formatMinutesAsHm(value: number, mode: 'compact' | 'full' = 'full'): string {
  const totalMinutes = Math.max(0, Math.round(value));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (mode === 'compact') {
    return `${hours}h ${String(minutes).padStart(2, '0')}m`;
  }
  return `${hours} h ${String(minutes).padStart(2, '0')} min`;
}

function isSleepAxis(label: string, unit?: string | null): boolean {
  return unit === 'min' && /sueñ/i.test(label);
}

export function ScatterCard({
  title,
  description,
  question,
  whyItMatters,
  data,
  xLabel,
  yLabel,
  xUnit,
  yUnit,
  sourceType,
  sourceName,
  aggregationWindow,
  normalizationNote,
}: {
  title: string;
  description: string;
  question: string;
  whyItMatters: string;
  data: Array<{ x: number; y: number; label: string }>;
  xLabel: string;
  yLabel: string;
  xUnit?: string | null;
  yUnit?: string | null;
  sourceType: SourceType;
  sourceName: string;
  aggregationWindow: string;
  normalizationNote?: string | null;
}) {
  const hasData = data.length > 0;
  const xIsSleep = isSleepAxis(xLabel, xUnit);
  const yIsSleep = isSleepAxis(yLabel, yUnit);

  return (
    <Card title={title} helpText={description}>
      <div className="chart-explain">
        <div>
          <strong>Pregunta:</strong> {question}
        </div>
        <div>
          <strong>Por qué importa:</strong> {whyItMatters}
        </div>
        <div className="chart-meta-row">
          <span>Eje X: {xLabel}</span>
          <span>Eje Y: {yLabel}</span>
          <span>Ventana: {aggregationWindow}</span>
          <SourceBadge type={sourceType} sourceName={sourceName} />
          <span>Fuente: {sourceName}</span>
        </div>
        {normalizationNote ? <div className="chart-note">Normalización: {normalizationNote}</div> : null}
      </div>

      <div className="chart-wrap">
        {!hasData ? (
          <div className="chart-empty">
            <p>Sin datos suficientes para mostrar esta correlación.</p>
            <p>{description}</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                type="number"
                dataKey="x"
                name={xLabel}
                tickFormatter={(value) => (xIsSleep ? formatMinutesAsHm(Number(value), 'compact') : compactTick(Number(value)))}
              />
              <YAxis
                type="number"
                dataKey="y"
                name={yLabel}
                tickFormatter={(value) => (yIsSleep ? formatMinutesAsHm(Number(value), 'compact') : compactTick(Number(value)))}
                width={72}
              />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                formatter={(value, _, item) => {
                  const key = item?.dataKey === 'x' ? xUnit : yUnit;
                  const axisIsSleep = item?.dataKey === 'x' ? xIsSleep : yIsSleep;
                  if (axisIsSleep && typeof value === 'number') {
                    return formatMinutesAsHm(value);
                  }
                  const valueText =
                    typeof value === 'number'
                      ? value.toLocaleString('es-ES', { maximumFractionDigits: 2 })
                      : String(value);
                  return key ? `${valueText} ${key}` : valueText;
                }}
                labelFormatter={(_, payload) => {
                  const row = Array.isArray(payload) && payload.length > 0 ? payload[0]?.payload : null;
                  return row?.label ? `Periodo: ${row.label}` : '';
                }}
              />
              <Scatter data={data} fill="#41d08f" />
            </ScatterChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  );
}
