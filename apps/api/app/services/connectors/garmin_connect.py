from __future__ import annotations

import logging
import os
from datetime import date, datetime, timedelta
from typing import Any

from app.core.config import get_settings
from app.services.connectors.base import (
    GarminActivityRecord,
    GarminDailyHealthRecord,
    GarminReadinessRecord,
    GarminSleepRecord,
    GarminSyncBundle,
)

logger = logging.getLogger(__name__)


class GarminConnectConnector:
    """Best-effort Garmin Connect connector using the `garminconnect` package."""

    def __init__(self) -> None:
        settings = get_settings()
        self.username = settings.garmin_username
        self.password = settings.garmin_password
        self.tokenstore = settings.garmin_tokenstore

    def _client(self):
        try:
            from garminconnect import Garmin  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                'garminconnect package is not installed. Install dependency or switch GARMIN_CONNECTOR=mock.'
            ) from exc

        client = Garmin(self.username, self.password)

        tokenstore_path = os.path.expanduser(self.tokenstore or '') if self.tokenstore else None
        tokenstore_usable = bool(
            tokenstore_path
            and os.path.isdir(tokenstore_path)
            and os.path.exists(os.path.join(tokenstore_path, 'oauth1_token.json'))
            and os.path.exists(os.path.join(tokenstore_path, 'oauth2_token.json'))
        )

        if tokenstore_usable:
            client.login(tokenstore=tokenstore_path)
            return client

        if not self.username or not self.password:
            raise RuntimeError(
                'Garmin authentication missing. Configure GARMIN_TOKENSTORE (recommended) '
                'or GARMIN_USERNAME/GARMIN_PASSWORD.'
            )

        client.login()
        return client

    def _safe_call(self, client, method: str, *args, **kwargs):
        fn = getattr(client, method, None)
        if not callable(fn):
            return None

        try:
            return fn(*args, **kwargs)
        except TypeError:
            # Try without kwargs when method signatures differ between versions.
            try:
                return fn(*args)
            except Exception:  # noqa: BLE001
                logger.debug('Garmin method %s call failed due to signature mismatch.', method)
                return None
        except Exception:  # noqa: BLE001
            logger.debug('Garmin method %s call failed.', method)
            return None

    def _normalize_activities(self, raw: Any) -> list[GarminActivityRecord]:
        if not raw or not isinstance(raw, list):
            return []

        normalized: list[GarminActivityRecord] = []
        for row in raw:
            if not isinstance(row, dict):
                continue

            start_local = row.get('startTimeLocal') or row.get('startTimeGMT')
            if not start_local:
                continue

            try:
                start_dt = datetime.fromisoformat(str(start_local).replace('Z', '+00:00'))
            except ValueError:
                continue

            distance_m = row.get('distance')
            duration_sec = row.get('duration') or row.get('movingDuration') or 0

            normalized.append(
                GarminActivityRecord(
                    external_id=str(row.get('activityId') or row.get('activityUUID') or start_dt.isoformat()),
                    start_time=start_dt.isoformat(),
                    activity_type=(row.get('activityType', {}) or {}).get('typeKey', 'unknown').lower(),
                    name=str(row.get('activityName') or 'Garmin Activity'),
                    duration_sec=float(duration_sec or 0),
                    distance_m=float(distance_m) if distance_m is not None else None,
                    elevation_gain_m=(
                        float(row.get('elevationGain')) if row.get('elevationGain') is not None else None
                    ),
                    avg_hr=int(row.get('averageHR')) if row.get('averageHR') is not None else None,
                    max_hr=int(row.get('maxHR')) if row.get('maxHR') is not None else None,
                    avg_speed_mps=(float(row.get('averageSpeed')) if row.get('averageSpeed') is not None else None),
                    avg_cadence=(float(row.get('averageRunCadence')) if row.get('averageRunCadence') is not None else None),
                    calories=(float(row.get('calories')) if row.get('calories') is not None else None),
                    training_load=(
                        float(row.get('aerobicTrainingEffect')) * 25
                        if row.get('aerobicTrainingEffect') is not None
                        else None
                    ),
                    intensity_minutes=None,
                )
            )

        return normalized

    def fetch(self, start_date: date, end_date: date, cursor: str | None = None) -> GarminSyncBundle:
        client = self._client()

        activities_raw = (
            self._safe_call(client, 'get_activities_by_date', start_date.isoformat(), end_date.isoformat())
            or self._safe_call(client, 'get_activities_by_date', start_date, end_date)
            or []
        )
        activities = self._normalize_activities(activities_raw)

        daily_health: list[GarminDailyHealthRecord] = []
        sleep_rows: list[GarminSleepRecord] = []
        readiness_rows: list[GarminReadinessRecord] = []

        day = start_date
        while day <= end_date:
            day_str = day.isoformat()

            stats = (
                self._safe_call(client, 'get_stats', day_str)
                or self._safe_call(client, 'get_user_summary', day_str)
                or {}
            )
            if not isinstance(stats, dict):
                stats = {}

            hrv = None
            hrv_block = stats.get('hrvData') or stats.get('hrvSummary')
            if isinstance(hrv_block, dict):
                if hrv_block.get('lastNightAvg') is not None:
                    hrv = float(hrv_block.get('lastNightAvg'))
                elif hrv_block.get('weeklyAvg') is not None:
                    hrv = float(hrv_block.get('weeklyAvg'))

            daily_health.append(
                GarminDailyHealthRecord(
                    external_id=f'health-{day_str}',
                    date=day_str,
                    resting_hr=(int(stats.get('restingHeartRate')) if stats.get('restingHeartRate') is not None else None),
                    hrv=hrv,
                    stress_avg=(float(stats.get('averageStressLevel')) if stats.get('averageStressLevel') is not None else None),
                    body_battery_high=(
                        int(stats.get('bodyBatteryMostRecentValue'))
                        if stats.get('bodyBatteryMostRecentValue') is not None
                        else None
                    ),
                    body_battery_low=None,
                    steps=(
                        int(stats.get('steps'))
                        if stats.get('steps') is not None
                        else (int(stats.get('totalSteps')) if stats.get('totalSteps') is not None else None)
                    ),
                    calories=(int(stats.get('totalKilocalories')) if stats.get('totalKilocalories') is not None else None),
                    weight_kg=(float(stats.get('weight')) if stats.get('weight') is not None else None),
                    body_fat_pct=(float(stats.get('bodyFat')) if stats.get('bodyFat') is not None else None),
                )
            )

            sleep_data = self._safe_call(client, 'get_sleep_data', day_str) or {}
            if not isinstance(sleep_data, dict):
                sleep_data = {}
            sleep_dto = sleep_data.get('dailySleepDTO') if isinstance(sleep_data.get('dailySleepDTO'), dict) else sleep_data
            sleep_scores = sleep_dto.get('sleepScores') if isinstance(sleep_dto.get('sleepScores'), dict) else {}
            overall_score = sleep_scores.get('overall')
            if isinstance(overall_score, dict):
                sleep_score_value = overall_score.get('value')
            else:
                sleep_score_value = overall_score

            sleep_rows.append(
                GarminSleepRecord(
                    external_id=f'sleep-{day_str}',
                    date=day_str,
                    sleep_duration_min=(
                        float(sleep_dto.get('sleepTimeSeconds', 0)) / 60 if sleep_dto.get('sleepTimeSeconds') else None
                    ),
                    sleep_score=(int(sleep_score_value) if sleep_score_value is not None else None),
                    deep_sleep_min=(
                        float(sleep_dto.get('deepSleepSeconds', 0)) / 60
                        if sleep_dto.get('deepSleepSeconds')
                        else None
                    ),
                    rem_sleep_min=(
                        float(sleep_dto.get('remSleepSeconds', 0)) / 60
                        if sleep_dto.get('remSleepSeconds')
                        else None
                    ),
                    awake_min=(
                        float(sleep_dto.get('awakeSleepSeconds', 0)) / 60
                        if sleep_dto.get('awakeSleepSeconds')
                        else None
                    ),
                )
            )

            readiness_raw = self._safe_call(client, 'get_training_readiness', day_str) or {}
            readiness: dict[str, Any]
            if isinstance(readiness_raw, list):
                first = readiness_raw[0] if readiness_raw else {}
                readiness = first if isinstance(first, dict) else {}
            elif isinstance(readiness_raw, dict):
                readiness = readiness_raw
            else:
                readiness = {}
            readiness_score = (
                readiness.get('overallScore')
                if readiness.get('overallScore') is not None
                else (
                    readiness.get('readinessScore')
                    if readiness.get('readinessScore') is not None
                    else readiness.get('score')
                )
            )
            recovery_hours = (
                readiness.get('recoveryHours')
                if readiness.get('recoveryHours') is not None
                else readiness.get('recoveryTimeHours')
            )
            acute_load = (
                readiness.get('acuteLoad')
                if readiness.get('acuteLoad') is not None
                else readiness.get('trainingLoad')
            )

            readiness_rows.append(
                GarminReadinessRecord(
                    external_id=f'readiness-{day_str}',
                    date=day_str,
                    readiness_score=(int(readiness_score) if readiness_score is not None else None),
                    recovery_time_hours=(float(recovery_hours) if recovery_hours is not None else None),
                    acute_load=(float(acute_load) if acute_load is not None else None),
                )
            )

            day += timedelta(days=1)

        return GarminSyncBundle(
            activities=activities,
            daily_health=daily_health,
            sleep=sleep_rows,
            readiness=readiness_rows,
        )
