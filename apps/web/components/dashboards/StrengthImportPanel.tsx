'use client';

import { ChangeEvent, useState } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

const exampleManualPayload = `[
  {
    "source": "manual",
    "source_session_id": "manual-2026-05-11-a",
    "session_date": "2026-05-11",
    "focus": "upper",
    "rpe": 7.5,
    "sets": [
      {"exercise": "bench press", "set_index": 1, "reps": 5, "load_kg": 80},
      {"exercise": "pull-up", "set_index": 1, "reps": 8, "load_kg": 0}
    ]
  }
]`;

export function StrengthImportPanel() {
  const [status, setStatus] = useState('');
  const [manualPayload, setManualPayload] = useState(exampleManualPayload);

  async function uploadFile(event: ChangeEvent<HTMLInputElement>, endpoint: string) {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setStatus('Subiendo archivo...');
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        body: formData,
      });
      if (!response.ok) {
        throw new Error('Importación fallida');
      }
      const payload = await response.json();
      setStatus(`Importación correcta: ${payload.imported_sessions} sesiones y ${payload.imported_sets} series.`);
    } catch {
      setStatus('Importación fallida. Verifica el formato del archivo y los logs del backend.');
    }
  }

  async function submitManual() {
    setStatus('Enviando registro manual...');
    try {
      const parsed = JSON.parse(manualPayload);
      const response = await fetch(`${API_BASE_URL}/api/strength/manual`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(parsed),
      });
      if (!response.ok) {
        throw new Error('Importación manual fallida');
      }
      const payload = await response.json();
      setStatus(`Importación manual correcta: ${payload.imported_sessions} sesiones y ${payload.imported_sets} series.`);
    } catch {
      setStatus('Importación manual fallida. Revisa el esquema JSON y los valores.');
    }
  }

  return (
    <section className="card" style={{ display: 'grid', gap: 12 }}>
      <h3 className="card-title" style={{ fontSize: 18, color: 'var(--text)' }}>
        Importación de fuerza
      </h3>
      <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>
        Esta fuente alimenta directamente volumen, frecuencia, progresión por ejercicio y estimaciones de 1RM.
      </div>

      <label>
        <div className="kpi-label">Archivo CSV</div>
        <input className="input" type="file" accept=".csv" onChange={(e) => uploadFile(e, '/api/strength/import/csv')} />
      </label>

      <label>
        <div className="kpi-label">Archivo JSON</div>
        <input className="input" type="file" accept=".json" onChange={(e) => uploadFile(e, '/api/strength/import/json')} />
      </label>

      <label>
        <div className="kpi-label">Registro manual (JSON)</div>
        <textarea className="textarea" value={manualPayload} onChange={(event) => setManualPayload(event.target.value)} />
      </label>

      <button className="button" type="button" onClick={submitManual}>
        Enviar registro manual
      </button>

      {status ? <div className="sync-feedback neutral">{status}</div> : null}
    </section>
  );
}
