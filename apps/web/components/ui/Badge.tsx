export function Badge({ value }: { value: 'good' | 'warning' | 'risk' | 'neutral' }) {
  const labelMap = {
    good: 'bien',
    warning: 'alerta',
    risk: 'riesgo',
    neutral: 'neutral',
  } as const;
  return <span className={`badge ${value}`}>{labelMap[value]}</span>;
}
