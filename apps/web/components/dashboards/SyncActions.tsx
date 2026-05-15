'use client';

import { useState } from 'react';

import { triggerSync } from '@/lib/api';

export function SyncActions() {
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  async function onSync() {
    setLoading(true);
    setMessage('');
    try {
      await triggerSync();
      setMessage('Sincronización completada. Recarga para ver métricas actualizadas.');
    } catch {
      setMessage('Sincronización fallida. Revisa logs del API y configuración del conector Garmin.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card" style={{ display: 'grid', gap: 10 }}>
      <h3 className="card-title">Sincronización de datos</h3>
      <button className="button" onClick={onSync} type="button" disabled={loading}>
        {loading ? 'Sincronizando...' : 'Ejecutar sincronización de Garmin'}
      </button>
      {message ? <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>{message}</div> : null}
    </div>
  );
}
