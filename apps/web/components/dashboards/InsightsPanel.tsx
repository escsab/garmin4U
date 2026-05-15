import { Card } from '@/components/ui/Card';
import { InsightCard } from '@/lib/types';

export function InsightsPanel({ insights, title = 'Conclusiones' }: { insights: InsightCard[]; title?: string }) {
  return (
    <Card title={title}>
      <div className="insight-list">
        {insights.length === 0 ? <div className="insight-item">Aún no hay señales destacables.</div> : null}
        {insights.map((insight, index) => (
          <div className="insight-item" key={`insight-${index}-${insight.title}`}>
            <h4>{insight.title}</h4>
            <p>{insight.summary}</p>
          </div>
        ))}
      </div>
    </Card>
  );
}
