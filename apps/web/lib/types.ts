export type KPIStatus = 'good' | 'warning' | 'risk' | 'neutral';
export type SourceType = 'direct' | 'derived' | 'estimated' | 'imported' | 'mixed';

export interface SyncResponse {
  status: 'ok' | 'partial' | 'error';
  streams: Record<string, number>;
  message: string;
}

export interface KPICard {
  key: string;
  label: string;
  value: number | string | null;
  unit?: string | null;
  trend?: number | null;
  status: KPIStatus;
}

export interface InsightCard {
  title: string;
  summary: string;
  severity: 'info' | 'warning' | 'risk';
}

export interface TimeseriesPoint {
  date: string;
  value: number | null;
}

export interface SeriesMeta {
  key: string;
  title: string;
  x_label: string;
  y_label: string;
  unit: string | null;
  granularity: 'daily' | 'weekly' | 'rolling' | 'per_session' | 'custom';
  source_type: SourceType;
  source_name: string;
  interpretation: string;
  note: string | null;
}

export interface HomeOverviewResponse {
  kpis: KPICard[];
  insights: InsightCard[];
  readiness: Record<string, number | string | null>;
}

export interface HealthDashboardResponse {
  metrics: Record<string, TimeseriesPoint[]>;
  baselines: Record<string, number | null>;
  anomalies: InsightCard[];
  metric_meta: Record<string, SeriesMeta>;
}

export interface PerformanceDashboardResponse {
  weekly_load: TimeseriesPoint[];
  acute_chronic_ratio: TimeseriesPoint[];
  consistency: TimeseriesPoint[];
  vo2_estimate: TimeseriesPoint[];
  metric_meta: Record<string, SeriesMeta>;
}

export interface RunningDashboardResponse {
  weekly_distance_km: TimeseriesPoint[];
  pace_trend_min_per_km: TimeseriesPoint[];
  hr_trend: TimeseriesPoint[];
  long_run_distance_km: TimeseriesPoint[];
  quality_sessions: TimeseriesPoint[];
  metric_meta: Record<string, SeriesMeta>;
}

export interface StrengthExerciseTrend {
  exercise: string;
  volume: TimeseriesPoint[];
  best_estimated_1rm: TimeseriesPoint[];
}

export interface StrengthSourceSummary {
  source: string;
  sessions: number;
  sets: number;
}

export interface StrengthProvenance {
  primary_source: string;
  source_summaries: StrengthSourceSummary[];
  notes: string[];
}

export interface StrengthDashboardResponse {
  weekly_volume_kg: TimeseriesPoint[];
  weekly_sessions: TimeseriesPoint[];
  key_exercises: StrengthExerciseTrend[];
  metric_meta: Record<string, SeriesMeta>;
  provenance: StrengthProvenance;
}

export interface CorrelationPoint {
  x: number;
  y: number;
  label: string;
}

export interface CorrelationSeries {
  key: string;
  title: string;
  question: string;
  why_it_matters: string;
  x_label: string;
  y_label: string;
  x_unit: string | null;
  y_unit: string | null;
  aggregation_window: string;
  source_type: SourceType;
  source_name: string;
  normalization_note: string | null;
  points: CorrelationPoint[];
}

export interface CorrelationsResponse {
  charts: CorrelationSeries[];
}

export interface TodaySignal {
  key: string;
  label: string;
  value: number | string | null;
  unit: string | null;
  source_type: SourceType;
  source_name: string;
  status: KPIStatus;
  note: string | null;
}

export interface TodayWorkoutRecommendation {
  session_type: string;
  objective: string;
  intensity_guidance: string;
  rationale: string[];
  certainty: 'firm' | 'suggestion';
  confidence: 'high' | 'medium' | 'low';
  note: string | null;
}

export interface TodayDashboardResponse {
  date: string;
  display_date: string;
  is_fallback: boolean;
  fallback_reason: string | null;
  has_today_data: boolean;
  today_data_completeness_pct: number;
  today_available_signals: number;
  total_signals: number;
  status_summary: string;
  key_message: string;
  data_completeness_pct: number;
  last_sync_at: string | null;
  last_sync_status: string | null;
  signals: TodaySignal[];
  workout: TodayWorkoutRecommendation;
}

export interface TimelineEvent {
  id: number;
  timestamp: string;
  type: string;
  title: string;
  description: string | null;
  tags: string[];
}

export interface TimelineResponse {
  events: TimelineEvent[];
}

export interface ChatMessageResponse {
  session_id: string;
  answer: string;
  observed_facts: string[];
  inferred_points: string[];
  recommendations: string[];
  uncertainty: string[];
}

export interface RecommendationResponse {
  date: string;
  today: string;
  tomorrow: string;
  weekly_focus: string[];
  rationale: string[];
}

export interface MicrocycleDay {
  date: string;
  modality: string;
  objective: string;
  intensity: string;
  notes: string;
}

export interface MicrocycleResponse {
  generated_at: string;
  week_start: string;
  week_end: string;
  days: MicrocycleDay[];
  guardrails: string[];
}

export interface AgentReportResponse {
  title: string;
  observations: string[];
  inferences: string[];
  actions: string[];
  uncertainty: string[];
}
