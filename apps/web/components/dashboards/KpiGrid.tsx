import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { KPICard } from '@/lib/types';

export function KpiGrid({ cards }: { cards: KPICard[] }) {
  const unitMap: Record<string, string> = {
    score: 'puntos',
    load: 'u',
    days: 'días',
    días: 'días',
    bpm: 'bpm',
    h: 'h',
  };
  if (cards.length === 0) {
    return (
      <div className="grid kpi">
        <Card>
          <div className="kpi-label">Estado general</div>
          <div style={{ marginTop: 8, color: 'var(--text-muted)' }}>
            Aún no hay KPIs disponibles. Sincroniza Garmin para poblar el resumen ejecutivo.
          </div>
        </Card>
      </div>
    );
  }
  return (
    <div className="grid kpi">
      {cards.map((card) => (
        <Card key={card.key}>
          <div className="kpi-label">{card.label}</div>
          <div className="kpi-value">
            {card.value ?? 'n/d'} <span className="kpi-unit">{card.unit ? unitMap[card.unit] || card.unit : ''}</span>
          </div>
          <Badge value={card.status} />
        </Card>
      ))}
    </div>
  );
}
