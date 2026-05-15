'use client';

import { useMemo, useState } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';

export function DateRangeControls() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const initialStart = useMemo(() => params.get('start_date') || '', [params]);
  const initialEnd = useMemo(() => params.get('end_date') || '', [params]);

  const [startDate, setStartDate] = useState(initialStart);
  const [endDate, setEndDate] = useState(initialEnd);

  function applyRange() {
    const next = new URLSearchParams(params.toString());
    if (startDate) next.set('start_date', startDate);
    else next.delete('start_date');

    if (endDate) next.set('end_date', endDate);
    else next.delete('end_date');

    router.push(`${pathname}?${next.toString()}`);
  }

  function clearRange() {
    setStartDate('');
    setEndDate('');
    const next = new URLSearchParams(params.toString());
    next.delete('start_date');
    next.delete('end_date');
    router.push(pathname + (next.toString() ? `?${next.toString()}` : ''));
  }

  return (
    <section className="card" aria-label="Filtro temporal">
      <div className="card-head" style={{ marginBottom: 10 }}>
        <h3 className="card-title">Rango temporal del análisis</h3>
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>
        <label>
          <div className="kpi-label">Desde</div>
          <input
            className="input"
            type="date"
            value={startDate}
            onChange={(event) => setStartDate(event.target.value)}
          />
        </label>
        <label>
          <div className="kpi-label">Hasta</div>
          <input
            className="input"
            type="date"
            value={endDate}
            onChange={(event) => setEndDate(event.target.value)}
          />
        </label>
        <button className="button" type="button" onClick={applyRange}>
          Aplicar rango
        </button>
        <button className="button" type="button" onClick={clearRange}>
          Quitar filtro
        </button>
      </div>
    </section>
  );
}
