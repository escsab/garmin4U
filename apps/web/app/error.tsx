'use client';

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div style={{ padding: 24 }}>
      <div className="card" style={{ display: 'grid', gap: 10 }}>
        <h3 className="card-title">Error inesperado en la interfaz</h3>
        <p style={{ margin: 0, color: 'var(--text-muted)' }}>
          El frontend entró en un estado inesperado. Reintenta o revisa la conectividad con el API.
        </p>
        <button className="button" type="button" onClick={() => reset()}>
          Reintentar
        </button>
      </div>
    </div>
  );
}
