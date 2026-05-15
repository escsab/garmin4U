export function EmptyState({
  title = 'No hay datos disponibles',
  message = 'Ejecuta una sincronización o importa datos para completar esta vista.',
}: {
  title?: string;
  message?: string;
}) {
  return (
    <section className="card" role="status" aria-live="polite">
      <div style={{ display: 'grid', gap: 8 }}>
        <h3 className="card-title" style={{ fontSize: 20, color: 'var(--text)', margin: 0 }}>
          {title}
        </h3>
        <p style={{ color: 'var(--text-muted)', margin: 0 }}>{message}</p>
      </div>
    </section>
  );
}
