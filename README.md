# Garmin4U

Garmin4U is a local-first personal sports analytics platform for hybrid athletes (strength + running). It combines Garmin data ingestion, structured strength training history, derived performance metrics, interactive dashboards, and an AI coaching layer with persistent context.

## Product Status
This repository was rebuilt from scratch in phased delivery:

- Phase 0: technical design document (`docs/technical-design.md`)
- Phase 1: foundations + runnable MVP (API, DB schema, sync, home/health/performance)
- Phase 2: advanced dashboards + derived metrics (running, strength, correlations, timeline)
- Phase 3: AI chat with retrieval + memory context
- Phase 4: recommendation and planning engine (daily/tomorrow/weekly guidance)
- Phase 5: UX polish, docs, env templates, startup scripts, limitations notes

## Architecture

### Monorepo layout

```text
apps/
  api/   FastAPI backend, ingestion, storage, metrics, AI orchestration
  web/   Next.js frontend, design system, dashboards, chat UI
docs/
  technical-design.md
  refinement-audit.md
  mobile-readiness-plan.md
  ai-layer.md
  connectors.md
  limitations-and-roadmap.md
```

### Backend stack
- FastAPI + SQLModel + SQLite/PostgreSQL
- APScheduler for local recurring sync
- Connector abstraction for Garmin ingestion
- Derived metrics pipeline and anomaly detection
- Retrieval-first AI chat and deterministic recommendation fallback

### Frontend stack
- Next.js + React + TypeScript
- Recharts interactive visualizations
- Dark-first premium dashboard UX with light mode toggle

## Core Features

### Data ingestion and storage
- Garmin sync endpoint: `POST /api/sync/garmin`
- Connector strategy:
  - `mock` (development default)
  - `garmin_connect` (real adapter using `garminconnect`, supports persistent token store)
- Raw payload persistence + hash-based dedup
- Normalized domain tables for activities, health, sleep, readiness, and strength

### Strength module
- JSON import: `POST /api/strength/import/json`
- CSV import: `POST /api/strength/import/csv`
- Manual logging: `POST /api/strength/manual`
- Exercise/set-level analysis including key lifts and estimated 1RM trends

### Dashboards
- Today (daily entrypoint with sync action)
- Health dashboard
- Fitness/performance dashboard
- Running dashboard
- Strength dashboard
- Correlations dashboard
- Unified timeline/journal

### AI coach
- Chat endpoint: `POST /api/coach/chat`
- Retrieves historical context and memory before answering
- Response schema separates:
  - observed facts
  - inferred points
  - recommendations
  - uncertainty

### Recommendation engine
- Endpoint: `GET /api/coach/recommendations`
- Generates today/tomorrow/weekly guidance based on load + recovery signals
- Daily auto-refresh job persists recommendation + microcycle for each new day

## Data Model Highlights
Key tables:
- `raw_garmin_payload`
- `activity`, `daily_health`, `sleep_summary`, `training_readiness`
- `strength_session`, `strength_set`
- `derived_metric`, `insight`, `timeline_event`
- `coach_memory`, `chat_session`, `chat_message`

## Local Setup

Prerequisites:
- Python 3.12+
- Node 22 LTS (see `.nvmrc`)

If using `nvm`:

```bash
nvm use || nvm install
```

## 1) Environment

```bash
cp .env.example .env
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.example apps/web/.env.local
```

## 2) Install dependencies

```bash
make api-install
make web-install
```

## 3) Seed demo data

```bash
make seed
```

## 4) Run services

Terminal A:
```bash
make api-dev
```

Terminal B:
```bash
make web-dev
```

Open `http://localhost:3000`.

Alternative one-command startup:

```bash
make up
```

Skip demo seed on boot (recommended once you switch to real Garmin sync):

```bash
SEED_ON_BOOT=0 make up
```

Stop services:

```bash
make down
```

Check status:

```bash
make status
```

## 5) Real Garmin login and sync

One-time Garmin login to create a reusable token store:

```bash
make garmin-auth
```

Then set in `apps/api/.env`:

```env
GARMIN_CONNECTOR=garmin_connect
GARMIN_TOKENSTORE=~/.garth
SCHEDULER_TIMEZONE=Europe/Madrid
DAILY_COACH_REFRESH_HOUR=4
DAILY_COACH_REFRESH_MINUTE=30
```

Run sync:

```bash
START=2026-01-01 END=2026-05-12 make sync
```

## Optional PostgreSQL

```bash
docker compose up -d postgres
```

Then set `DATABASE_URL` in `apps/api/.env`, for example:

```text
DATABASE_URL=postgresql+psycopg://garmin4u:garmin4u@localhost:5432/garmin4u
```

## API Snapshot

- `GET /healthz`
- `POST /api/sync/garmin`
- `GET /api/dashboard/home`
- `GET /api/dashboard/today`
- `GET /api/dashboard/health`
- `GET /api/dashboard/performance`
- `GET /api/dashboard/running`
- `GET /api/dashboard/strength`
- `GET /api/dashboard/correlations`
- `GET /api/dashboard/timeline`
- `POST /api/strength/import/csv`
- `POST /api/strength/import/json`
- `POST /api/strength/manual`
- `POST /api/coach/chat`
- `GET /api/coach/recommendations`
- `GET /api/coach/microcycle`
- `GET /api/coach/analysis/week`
- `GET /api/coach/analysis/month`
- `GET /api/coach/analysis/recovery`
- `GET /api/coach/analysis/strength`
- `GET /api/coach/analysis/hybrid-plan`

## Testing

Backend tests:

```bash
make api-test
```

Included tests currently cover:
- strength import parser behavior
- recommendation response contract
- Garmin connector auth fallback
- empty-data dashboard behavior

Example strength files are included in:
- `examples/strength-sample.csv`
- `examples/strength-sample.json`

## Regression Gate

Before/after meaningful changes, run:

```bash
make regression
```

This runs:
- backend tests (`pytest`)
- API smoke checks (`scripts/smoke_check.py`)
- frontend production build (`next build`)

## Real Integrations

For real Garmin and OpenAI account wiring, see:
- `docs/real-integrations.md`

Validation command:

```bash
make validate-real
```

Or validate each integration independently:

```bash
make validate-garmin
make validate-openai
```

## Security and privacy
- Secrets are backend-only environment variables.
- No Garmin credentials or AI keys are exposed to frontend bundles.
- Platform is local-first and self-host-friendly.

## Known limitations
See `docs/limitations-and-roadmap.md`.

## Disclaimer
This project provides training analytics and coaching guidance, not medical advice.
