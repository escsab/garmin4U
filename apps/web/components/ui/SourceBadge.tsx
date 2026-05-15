import { SourceType } from '@/lib/types';

const sourceTypeMap: Record<SourceType, string> = {
  direct: 'Directo',
  derived: 'Derivado',
  estimated: 'Estimado',
  imported: 'Importado',
  mixed: 'Mixto',
};

export function SourceBadge({ type, sourceName }: { type: SourceType; sourceName?: string }) {
  return (
    <span className="source-badge" title={sourceName || undefined}>
      {sourceTypeMap[type]}
    </span>
  );
}
