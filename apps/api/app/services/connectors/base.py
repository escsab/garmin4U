from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass
class GarminActivityRecord:
    external_id: str
    start_time: str
    activity_type: str
    name: str
    duration_sec: float
    distance_m: float | None
    elevation_gain_m: float | None
    avg_hr: int | None
    max_hr: int | None
    avg_speed_mps: float | None
    avg_cadence: float | None
    calories: float | None
    training_load: float | None
    intensity_minutes: int | None


@dataclass
class GarminDailyHealthRecord:
    external_id: str
    date: str
    resting_hr: int | None
    hrv: float | None
    stress_avg: float | None
    body_battery_high: int | None
    body_battery_low: int | None
    steps: int | None
    calories: int | None
    weight_kg: float | None
    body_fat_pct: float | None


@dataclass
class GarminSleepRecord:
    external_id: str
    date: str
    sleep_duration_min: float | None
    sleep_score: int | None
    deep_sleep_min: float | None
    rem_sleep_min: float | None
    awake_min: float | None


@dataclass
class GarminReadinessRecord:
    external_id: str
    date: str
    readiness_score: int | None
    recovery_time_hours: float | None
    acute_load: float | None


@dataclass
class GarminSyncBundle:
    activities: list[GarminActivityRecord]
    daily_health: list[GarminDailyHealthRecord]
    sleep: list[GarminSleepRecord]
    readiness: list[GarminReadinessRecord]


class GarminConnector(Protocol):
    def fetch(self, start_date: date, end_date: date, cursor: str | None = None) -> GarminSyncBundle:
        ...
