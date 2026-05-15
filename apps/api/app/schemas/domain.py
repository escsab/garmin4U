from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SyncRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None


class SyncResponse(BaseModel):
    status: Literal['ok', 'partial', 'error']
    streams: dict[str, int]
    message: str


SourceType = Literal['direct', 'derived', 'estimated', 'imported', 'mixed']


class DateRangeParams(BaseModel):
    start_date: date | None = None
    end_date: date | None = None


class KPICard(BaseModel):
    key: str
    label: str
    value: float | int | str | None
    unit: str | None = None
    trend: float | None = None
    status: Literal['good', 'warning', 'risk', 'neutral'] = 'neutral'


class InsightCard(BaseModel):
    title: str
    summary: str
    severity: Literal['info', 'warning', 'risk'] = 'info'


class SeriesMeta(BaseModel):
    key: str
    title: str
    x_label: str
    y_label: str
    unit: str | None = None
    granularity: Literal['daily', 'weekly', 'rolling', 'per_session', 'custom']
    source_type: SourceType
    source_name: str
    interpretation: str
    note: str | None = None


class HomeOverviewResponse(BaseModel):
    kpis: list[KPICard]
    insights: list[InsightCard]
    readiness: dict[str, Any]


class TimeseriesPoint(BaseModel):
    date: date
    value: float | int | None


class HealthDashboardResponse(BaseModel):
    metrics: dict[str, list[TimeseriesPoint]]
    baselines: dict[str, float | None]
    anomalies: list[InsightCard]
    metric_meta: dict[str, SeriesMeta] = Field(default_factory=dict)


class PerformanceDashboardResponse(BaseModel):
    weekly_load: list[TimeseriesPoint]
    acute_chronic_ratio: list[TimeseriesPoint]
    consistency: list[TimeseriesPoint]
    vo2_estimate: list[TimeseriesPoint]
    metric_meta: dict[str, SeriesMeta] = Field(default_factory=dict)


class RunningDashboardResponse(BaseModel):
    weekly_distance_km: list[TimeseriesPoint]
    pace_trend_min_per_km: list[TimeseriesPoint]
    hr_trend: list[TimeseriesPoint]
    long_run_distance_km: list[TimeseriesPoint]
    quality_sessions: list[TimeseriesPoint]
    metric_meta: dict[str, SeriesMeta] = Field(default_factory=dict)


class StrengthExerciseTrend(BaseModel):
    exercise: str
    volume: list[TimeseriesPoint]
    best_estimated_1rm: list[TimeseriesPoint]


class StrengthSourceSummary(BaseModel):
    source: str
    sessions: int
    sets: int


class StrengthProvenance(BaseModel):
    primary_source: str
    source_summaries: list[StrengthSourceSummary] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class StrengthDashboardResponse(BaseModel):
    weekly_volume_kg: list[TimeseriesPoint]
    weekly_sessions: list[TimeseriesPoint]
    key_exercises: list[StrengthExerciseTrend]
    metric_meta: dict[str, SeriesMeta] = Field(default_factory=dict)
    provenance: StrengthProvenance


class CorrelationPoint(BaseModel):
    x: float
    y: float
    label: str


class CorrelationSeries(BaseModel):
    key: str
    title: str
    question: str
    why_it_matters: str
    x_label: str
    y_label: str
    x_unit: str | None = None
    y_unit: str | None = None
    aggregation_window: str
    source_type: SourceType
    source_name: str
    normalization_note: str | None = None
    points: list[CorrelationPoint]


class CorrelationsResponse(BaseModel):
    charts: list[CorrelationSeries]


class TodaySignal(BaseModel):
    key: str
    label: str
    value: float | int | str | None
    unit: str | None = None
    source_type: SourceType
    source_name: str
    status: Literal['good', 'warning', 'risk', 'neutral'] = 'neutral'
    note: str | None = None


class TodayWorkoutRecommendation(BaseModel):
    session_type: str
    objective: str
    intensity_guidance: str
    rationale: list[str]
    certainty: Literal['firm', 'suggestion']
    confidence: Literal['high', 'medium', 'low']
    note: str | None = None


class TodayDashboardResponse(BaseModel):
    date: date
    display_date: date
    is_fallback: bool = False
    fallback_reason: str | None = None
    has_today_data: bool
    today_data_completeness_pct: int
    today_available_signals: int
    total_signals: int
    status_summary: str
    key_message: str
    data_completeness_pct: int
    last_sync_at: datetime | None = None
    last_sync_status: str | None = None
    signals: list[TodaySignal]
    workout: TodayWorkoutRecommendation


class TimelineEventResponse(BaseModel):
    id: int
    timestamp: datetime
    type: str
    title: str
    description: str | None
    tags: list[str] = Field(default_factory=list)


class TimelineResponse(BaseModel):
    events: list[TimelineEventResponse]


class StrengthSetInput(BaseModel):
    exercise: str
    set_index: int = 1
    reps: int | None = None
    load_kg: float | None = None
    rir: float | None = None
    is_assisted: bool = False
    assistance_kg: float | None = None
    notes: str | None = None


class StrengthSessionInput(BaseModel):
    source: str = 'manual'
    source_session_id: str
    session_date: date
    started_at: datetime | None = None
    duration_min: float | None = None
    focus: str | None = None
    rpe: float | None = None
    notes: str | None = None
    sets: list[StrengthSetInput] = Field(default_factory=list)


class ImportStrengthResponse(BaseModel):
    imported_sessions: int
    imported_sets: int


class ChatMessageInput(BaseModel):
    message: str
    session_id: str | None = None


class ChatMessageResponse(BaseModel):
    session_id: str
    answer: str
    observed_facts: list[str]
    inferred_points: list[str]
    recommendations: list[str]
    uncertainty: list[str]


class RecommendationResponse(BaseModel):
    date: date
    today: str
    tomorrow: str
    weekly_focus: list[str]
    rationale: list[str]


class MicrocycleDay(BaseModel):
    date: date
    modality: str
    objective: str
    intensity: str
    notes: str


class MicrocycleResponse(BaseModel):
    generated_at: date
    week_start: date
    week_end: date
    days: list[MicrocycleDay]
    guardrails: list[str]


class AgentReportResponse(BaseModel):
    title: str
    observations: list[str]
    inferences: list[str]
    actions: list[str]
    uncertainty: list[str]
