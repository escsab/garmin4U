'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';

import { getTodayDashboard, triggerSync } from '@/lib/api';

export function TodaySyncAction({ todayDate }: { todayDate: string }) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [tone, setTone] = useState<'good' | 'warning' | 'risk' | 'neutral'>('neutral');

  async function onRefreshToday() {
    setLoading(true);
    setMessage('');
    setTone('neutral');

    try {
      const sync = await triggerSync(todayDate, todayDate);
      const today = await getTodayDashboard();
      const displayedSignals = today.signals.filter((signal) => signal.value !== null && signal.value !== undefined).length;
      const totalSignals = today.total_signals || today.signals.length;
      const displayDate = new Date(today.display_date).toLocaleDateString('es-ES');

      if (sync.status === 'error') {
        setTone('risk');
        setMessage(`Sincronización fallida: ${sync.message}`);
      } else if (today.is_fallback && displayedSignals > 0) {
        setTone('good');
        setMessage(
          `Sincronización correcta. Hoy aún está incompleto (${today.today_available_signals}/${totalSignals}), mostrando ${displayDate} con datos utilizables (${displayedSignals}/${totalSignals}).`,
        );
      } else if (!today.has_today_data) {
        setTone('warning');
        setMessage(
          `Sincronización correcta, pero Garmin todavía no expone señales cerradas de hoy (${today.today_available_signals}/${totalSignals}).`,
        );
      } else {
        setTone('good');
        setMessage(`Sincronización correcta. Datos de hoy actualizados (${today.today_available_signals}/${totalSignals} señales).`);
      }

      window.setTimeout(() => router.refresh(), 650);
    } catch (error) {
      setTone('risk');
      const messageText = error instanceof Error ? error.message : 'Error desconocido de sincronización.';
      setMessage(`No se pudo sincronizar: ${messageText}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: 'grid', gap: 8 }}>
      <button className="button" type="button" onClick={onRefreshToday} disabled={loading}>
        {loading ? 'Sincronizando datos diarios...' : 'Actualizar datos de Garmin'}
      </button>
      {message ? <div className={`sync-feedback ${tone}`}>{message}</div> : null}
    </div>
  );
}
