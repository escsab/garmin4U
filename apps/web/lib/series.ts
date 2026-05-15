import { TimeseriesPoint } from '@/lib/types';

export function seriesHasValues(series: TimeseriesPoint[] | null | undefined): boolean {
  return (series || []).some((point) => point.value !== null && point.value !== undefined);
}
