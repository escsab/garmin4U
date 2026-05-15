from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from random import Random

from app.services.connectors.base import (
    GarminActivityRecord,
    GarminDailyHealthRecord,
    GarminReadinessRecord,
    GarminSleepRecord,
    GarminSyncBundle,
)


class MockGarminConnector:
    """Deterministic synthetic data used for local-first development and tests."""

    def fetch(self, start_date: date, end_date: date, cursor: str | None = None) -> GarminSyncBundle:
        activities: list[GarminActivityRecord] = []
        health: list[GarminDailyHealthRecord] = []
        sleep: list[GarminSleepRecord] = []
        readiness: list[GarminReadinessRecord] = []

        day = start_date
        while day <= end_date:
            rng = Random(day.toordinal())
            dow = day.weekday()

            baseline_rhr = 48 + rng.randint(0, 8)
            sleep_min = 390 + rng.randint(-70, 80)
            stress = 22 + rng.randint(-8, 22)

            steps = 9000 + rng.randint(-2500, 3500)
            weight_kg = 81.5 + (rng.randint(-8, 8) / 10)
            hrv = 52 + rng.randint(-10, 15)
            body_battery_high = 75 + rng.randint(-15, 20)
            body_battery_low = 12 + rng.randint(0, 24)

            health.append(
                GarminDailyHealthRecord(
                    external_id=f'health-{day.isoformat()}',
                    date=day.isoformat(),
                    resting_hr=baseline_rhr,
                    hrv=float(hrv),
                    stress_avg=float(max(5, stress)),
                    body_battery_high=max(20, min(100, body_battery_high)),
                    body_battery_low=max(5, min(80, body_battery_low)),
                    steps=max(1000, steps),
                    calories=2400 + rng.randint(-250, 450),
                    weight_kg=round(weight_kg, 1),
                    body_fat_pct=16.0 + (rng.randint(-8, 8) / 10),
                )
            )

            sleep.append(
                GarminSleepRecord(
                    external_id=f'sleep-{day.isoformat()}',
                    date=day.isoformat(),
                    sleep_duration_min=float(max(240, sleep_min)),
                    sleep_score=max(40, min(95, 70 + rng.randint(-20, 20))),
                    deep_sleep_min=float(max(30, 95 + rng.randint(-25, 30))),
                    rem_sleep_min=float(max(30, 85 + rng.randint(-20, 25))),
                    awake_min=float(max(5, 40 + rng.randint(-20, 35))),
                )
            )

            readiness_score = max(20, min(100, 65 + rng.randint(-30, 25)))
            readiness.append(
                GarminReadinessRecord(
                    external_id=f'readiness-{day.isoformat()}',
                    date=day.isoformat(),
                    readiness_score=readiness_score,
                    recovery_time_hours=float(max(4, 28 + rng.randint(-14, 24))),
                    acute_load=float(max(20, 110 + rng.randint(-40, 55))),
                )
            )

            run_day = dow in (1, 3, 6)
            if run_day:
                distance_km = 5.5 + rng.random() * 7.5
                duration_sec = (distance_km * (330 + rng.randint(-30, 40)))
                avg_speed = (distance_km * 1000) / duration_sec
                start_at = datetime.combine(day, time(6, 5), tzinfo=timezone.utc)

                activities.append(
                    GarminActivityRecord(
                        external_id=f'run-{day.isoformat()}',
                        start_time=start_at.isoformat(),
                        activity_type='running',
                        name='Morning Run',
                        duration_sec=round(duration_sec, 2),
                        distance_m=round(distance_km * 1000, 2),
                        elevation_gain_m=float(55 + rng.randint(-25, 60)),
                        avg_hr=140 + rng.randint(-8, 14),
                        max_hr=165 + rng.randint(-7, 16),
                        avg_speed_mps=round(avg_speed, 3),
                        avg_cadence=float(160 + rng.randint(-8, 12)),
                        calories=float(420 + rng.randint(-80, 210)),
                        training_load=float(70 + rng.randint(-20, 45)),
                        intensity_minutes=max(15, int(duration_sec // 60 * 0.55)),
                    )
                )

            bike_day = dow == 5 and rng.random() > 0.35
            if bike_day:
                duration_sec = float(3000 + rng.randint(-600, 1400))
                start_at = datetime.combine(day, time(7, 0), tzinfo=timezone.utc)
                activities.append(
                    GarminActivityRecord(
                        external_id=f'ride-{day.isoformat()}',
                        start_time=start_at.isoformat(),
                        activity_type='cycling',
                        name='Aerobic Ride',
                        duration_sec=duration_sec,
                        distance_m=float(18000 + rng.randint(-4000, 9000)),
                        elevation_gain_m=float(120 + rng.randint(-40, 180)),
                        avg_hr=132 + rng.randint(-10, 12),
                        max_hr=158 + rng.randint(-8, 14),
                        avg_speed_mps=float(5.6 + rng.random() * 2),
                        avg_cadence=float(84 + rng.randint(-9, 11)),
                        calories=float(520 + rng.randint(-140, 220)),
                        training_load=float(62 + rng.randint(-18, 40)),
                        intensity_minutes=max(15, int(duration_sec // 60 * 0.45)),
                    )
                )

            day += timedelta(days=1)

        return GarminSyncBundle(
            activities=activities,
            daily_health=health,
            sleep=sleep,
            readiness=readiness,
        )
