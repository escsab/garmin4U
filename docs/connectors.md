# Connector and Pipeline Documentation

## Connector Abstraction
Connectors implement a common `fetch(start_date, end_date, cursor)` interface and return a `GarminSyncBundle`.

Current connectors:
- `MockGarminConnector` (`GARMIN_CONNECTOR=mock`): deterministic synthetic data for local development.
- `GarminConnectConnector` (`GARMIN_CONNECTOR=garmin_connect`): real adapter using `garminconnect`, supports persistent OAuth token store (`GARMIN_TOKENSTORE`) and credential fallback (`GARMIN_USERNAME` / `GARMIN_PASSWORD`), with graceful handling for missing fields/methods.

## Ingestion Pipeline
1. `POST /api/sync/garmin` (or scheduler) triggers sync.
2. Raw source payloads are persisted in `raw_garmin_payload` with SHA-256 hash dedup.
3. Payloads are normalized into domain tables:
   - `activity`
   - `daily_health`
   - `sleep_summary`
   - `training_readiness`
4. Derived metrics are recomputed in `derived_metric`.
5. Rule-based anomaly insights are generated in `insight` and pushed to timeline.

## Incremental Strategy
- Default sync window is controlled by `SYNC_DEFAULT_LOOKBACK_DAYS`.
- Overlap windows are used to capture late updates from sources.
- Stream-level status is tracked in `sync_state`.

## Strength Data Connectors
Strength ingestion currently supports:
- JSON file upload: `POST /api/strength/import/json`
- CSV file upload: `POST /api/strength/import/csv`
- Manual payload submission: `POST /api/strength/manual`

The import format maps sessions and sets into:
- `strength_session`
- `strength_set`

## Error Handling
- Sync failures are captured per stream in `sync_state.last_error`.
- Missing fields are accepted via nullable schema columns.
- Parsing errors in CSV/JSON return explicit 400 responses without corrupting state.
