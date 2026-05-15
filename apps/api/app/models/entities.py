from datetime import date as date_type
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import Column, JSON, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(SQLModel, table=True):
    __tablename__ = 'user_profile'

    id: str = Field(primary_key=True, default='default-user')
    display_name: str = Field(default='Athlete')
    sex: str = Field(default='male')
    training_time_preference: str = Field(default='early_morning')
    goals: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    coaching_preferences: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class SyncState(SQLModel, table=True):
    __tablename__ = 'sync_state'
    __table_args__ = (UniqueConstraint('user_id', 'stream', name='uq_sync_state_user_stream'),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    stream: str = Field(index=True)
    last_synced_at: datetime | None = Field(default=None)
    cursor: str | None = Field(default=None)
    last_status: str = Field(default='never')
    last_error: str | None = Field(default=None)


class RawGarminPayload(SQLModel, table=True):
    __tablename__ = 'raw_garmin_payload'
    __table_args__ = (
        UniqueConstraint(
            'user_id',
            'stream',
            'external_id',
            'payload_hash',
            name='uq_raw_payload_dedup',
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    stream: str = Field(index=True)
    external_id: str = Field(index=True)
    recorded_at: datetime | None = Field(default=None, index=True)
    payload_hash: str = Field(index=True)
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    ingested_at: datetime = Field(default_factory=utcnow)


class Activity(SQLModel, table=True):
    __tablename__ = 'activity'
    __table_args__ = (UniqueConstraint('user_id', 'source', 'external_id', name='uq_activity_source'),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    source: str = Field(default='garmin')
    external_id: str = Field(index=True)

    start_time: datetime = Field(index=True)
    activity_type: str = Field(index=True)
    name: str = Field(default='Workout')

    duration_sec: float = Field(default=0)
    distance_m: float | None = Field(default=None)
    elevation_gain_m: float | None = Field(default=None)

    avg_hr: int | None = Field(default=None)
    max_hr: int | None = Field(default=None)
    avg_speed_mps: float | None = Field(default=None)
    avg_cadence: float | None = Field(default=None)

    calories: float | None = Field(default=None)
    training_load: float | None = Field(default=None)
    intensity_minutes: int | None = Field(default=None)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class DailyHealth(SQLModel, table=True):
    __tablename__ = 'daily_health'
    __table_args__ = (UniqueConstraint('user_id', 'date', name='uq_daily_health_date'),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    resting_hr: int | None = Field(default=None)
    hrv: float | None = Field(default=None)
    stress_avg: float | None = Field(default=None)
    body_battery_high: int | None = Field(default=None)
    body_battery_low: int | None = Field(default=None)

    steps: int | None = Field(default=None)
    calories: int | None = Field(default=None)
    weight_kg: float | None = Field(default=None)
    body_fat_pct: float | None = Field(default=None)

    updated_at: datetime = Field(default_factory=utcnow)


class SleepSummary(SQLModel, table=True):
    __tablename__ = 'sleep_summary'
    __table_args__ = (UniqueConstraint('user_id', 'date', name='uq_sleep_summary_date'),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    sleep_duration_min: float | None = Field(default=None)
    sleep_score: int | None = Field(default=None)
    deep_sleep_min: float | None = Field(default=None)
    rem_sleep_min: float | None = Field(default=None)
    awake_min: float | None = Field(default=None)

    updated_at: datetime = Field(default_factory=utcnow)


class TrainingReadiness(SQLModel, table=True):
    __tablename__ = 'training_readiness'
    __table_args__ = (UniqueConstraint('user_id', 'date', name='uq_training_readiness_date'),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    readiness_score: int | None = Field(default=None)
    recovery_time_hours: float | None = Field(default=None)
    acute_load: float | None = Field(default=None)

    updated_at: datetime = Field(default_factory=utcnow)


class StrengthSession(SQLModel, table=True):
    __tablename__ = 'strength_session'
    __table_args__ = (
        UniqueConstraint('user_id', 'source', 'source_session_id', name='uq_strength_source_session'),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    source: str = Field(default='manual')
    source_session_id: str = Field(index=True)

    session_date: date_type = Field(index=True)
    started_at: datetime | None = Field(default=None, index=True)
    duration_min: float | None = Field(default=None)
    focus: str | None = Field(default=None)
    rpe: float | None = Field(default=None)
    notes: str | None = Field(default=None)

    created_at: datetime = Field(default_factory=utcnow)

    sets: list['StrengthSet'] = Relationship(back_populates='session')


class StrengthSet(SQLModel, table=True):
    __tablename__ = 'strength_set'

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key='strength_session.id', index=True)

    exercise: str = Field(index=True)
    set_index: int = Field(default=1)
    reps: int | None = Field(default=None)
    load_kg: float | None = Field(default=None)
    rir: float | None = Field(default=None)
    is_assisted: bool = Field(default=False)
    assistance_kg: float | None = Field(default=None)
    notes: str | None = Field(default=None)

    session: StrengthSession | None = Relationship(back_populates='sets')


class DerivedMetric(SQLModel, table=True):
    __tablename__ = 'derived_metric'
    __table_args__ = (
        UniqueConstraint('user_id', 'date', 'metric_key', 'window', name='uq_derived_metric_key'),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    metric_key: str = Field(index=True)
    metric_value: float = Field(default=0)
    metric_unit: str = Field(default='unitless')
    modality: str = Field(default='mixed', index=True)
    window: str = Field(default='daily', index=True)
    metric_meta: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    updated_at: datetime = Field(default_factory=utcnow)


class Insight(SQLModel, table=True):
    __tablename__ = 'insight'

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    title: str
    summary: str
    severity: str = Field(default='info')
    evidence: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    source: str = Field(default='rule')
    created_at: datetime = Field(default_factory=utcnow)


class CoachMemory(SQLModel, table=True):
    __tablename__ = 'coach_memory'

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    memory_type: str = Field(index=True)
    memory_key: str = Field(index=True)
    value: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    confidence: float = Field(default=0.8)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class CoachRecommendation(SQLModel, table=True):
    __tablename__ = 'coach_recommendation'

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: date_type = Field(index=True)

    scope: str = Field(default='day', index=True)
    title: str
    details: str
    rationale: str
    confidence: float = Field(default=0.7)
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    created_at: datetime = Field(default_factory=utcnow)


class TimelineEvent(SQLModel, table=True):
    __tablename__ = 'timeline_event'

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    event_time: datetime = Field(index=True)
    event_type: str = Field(index=True)

    title: str
    description: str | None = Field(default=None)
    source: str = Field(default='system')

    ref_table: str | None = Field(default=None)
    ref_id: str | None = Field(default=None)
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))


class ChatSession(SQLModel, table=True):
    __tablename__ = 'chat_session'

    id: str = Field(primary_key=True)
    user_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class ChatMessage(SQLModel, table=True):
    __tablename__ = 'chat_message'

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(foreign_key='chat_session.id', index=True)
    user_id: str = Field(index=True)
    role: str = Field(index=True)
    content: str
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)
