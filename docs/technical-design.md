# Garmin4U Technical Design

## 1. Product Vision

### What the application does
Garmin4U is a personal performance intelligence platform that combines Garmin Connect health/activity data with structured strength training history and an AI coaching layer. It transforms fragmented data into decisions about training load, recovery, and progression.

### Who it is for
Single-user local-first deployment for an adult hybrid athlete (strength + running) who wants practical coaching support backed by their own data.

### What problems it solves
- Garmin data is rich but fragmented across views and often weak for detailed strength analysis.
- Training decisions are often made without integrating fatigue, readiness, and multi-modal load.
- Generic AI assistants do not maintain persistent training context and often invent conclusions.
- It is hard to compare periods, detect plateaus, and understand recovery-performance relationships.

### Main user journeys
1. Connect Garmin account and run sync.
2. Import strength history from CSV/JSON (and optionally log manually).
3. Review Home KPIs for today/week/month and identify warnings.
4. Deep dive in Health, Running, Strength, and Correlations dashboards.
5. Use timeline to inspect key sessions/events and context.
6. Ask AI coach questions grounded in stored history.
7. Receive daily/weekly recommendations and hybrid microcycle suggestions.

## 2. Proposed Architecture

### Frontend architecture
- Next.js App Router + TypeScript.
- Server components for initial fetch + client components for interactive charts.
- Feature-based modules:
  - `app/(dashboard)/...` routes for Home/Health/Running/Strength/Correlations/Timeline/Coach
  - `components/ui` design-system primitives
  - `components/charts` reusable chart wrappers
  - `lib/api-client` typed backend client
  - `lib/types` shared frontend DTO types

### Backend architecture
- FastAPI service exposing:
  - ingestion/sync endpoints
  - domain query endpoints
  - derived metrics endpoints
  - AI coach endpoint
- Layered modules:
  - `api` (routers)
  - `domain` (business logic)
  - `repositories` (DB access)
  - `models` (SQLModel entities)
  - `services` (ingestion, metric derivation, recommendations, AI orchestration)

### Data ingestion architecture
- Adapter-based connector framework:
  - `GarminConnector` interface
  - `MockGarminConnector` for local/dev fallback
  - future `GarminConnectConnector` implementation
- Sync orchestrator handles:
  - scheduled sync / manual sync
  - incremental windows by source + cursor state
  - retries with exponential backoff
  - idempotent upsert + dedup by source identifiers

### AI architecture
- Retrieval-first pipeline:
  - intent parsing (question classification)
  - context assembly from domain summaries + relevant facts
  - guarded response generation with explicit sections: `Observed`, `Inference`, `Recommendation`, `Uncertainty`
- Memory subsystem persists user profile/goals/preferences and coaching context snapshots.
- Model adapter abstraction to support OpenAI-compatible models or local models.

### Storage and persistence architecture
- SQL database via SQLModel/SQLAlchemy.
- Environment-based DB URL:
  - default local SQLite for bootstrap (`sqlite:///./data/garmin4u.db`)
  - PostgreSQL supported via `DATABASE_URL`.
- Clear separation tables:
  - raw ingest tables
  - normalized domain tables
  - derived metric tables
  - AI insights/memory tables

### Design justification
- Next.js + FastAPI provides high UI quality and strong Python analytics ecosystem.
- SQLModel gives typed ORM models with clean migration path.
- Adapter ingestion allows robust fallback when Garmin field coverage changes.
- Retrieval-first AI design maximizes grounding and minimizes hallucinations.

## 3. Technology Choices

### Frontend stack
- Next.js 15 + React 19 + TypeScript
- Tailwind CSS + custom design tokens
- Recharts for interactive charts
- TanStack Query for client-side data fetching and caching
- Why: productive modern stack with strong UX and maintainable typed components.

### Backend stack
- Python 3.12 + FastAPI + Pydantic v2
- SQLModel/SQLAlchemy + Alembic-style migration folder
- APScheduler for periodic local sync jobs
- Why: high development speed and rich data-processing ecosystem.

### Database
- Local SQLite bootstrap and PostgreSQL production target.
- Why: easy local start, clean upgrade path, reliable analytical queries.

### ORM / data layer
- SQLModel for typed models and straightforward CRUD/querying.
- Why: concise model definitions and manageable complexity for a personal platform.

### Charting library
- Recharts with custom wrappers and themed tooltips.
- Why: flexible interactive charts with solid React compatibility.

### Background job / sync approach
- APScheduler in API process for local-friendly periodic sync.
- CLI sync command for manual control and CI/testing.
- Why: simple operational model without requiring distributed queue infra.

### AI integration approach
- `AIProvider` interface with pluggable model adapters.
- Retrieval/context builder driven by DB queries.
- Optional OpenAI integration via server-side API key.
- Why: avoids lock-in and keeps reasoning grounded in local data.

## 4. Data Model

### Core entities
- `user_profile`
- `sync_state`
- `raw_garmin_payload`
- `activity`
- `daily_health`
- `sleep_summary`
- `training_readiness`
- `strength_session`
- `strength_set`
- `derived_metric`
- `insight`
- `coach_memory`
- `coach_recommendation`
- `timeline_event`

### Relationships
- `user_profile` 1:N `activity`, `daily_health`, `strength_session`, `coach_memory`
- `strength_session` 1:N `strength_set`
- `activity` and `strength_session` feed `derived_metric`
- `insight` and `coach_recommendation` link to source date range + evidence references
- `timeline_event` references activity/strength/insight records (polymorphic pointer fields)

### Data-layer separation
1. Raw source data: immutable payload snapshots with metadata/hash.
2. Normalized data: canonical domain tables (activity/health/strength).
3. Derived metrics: precomputed daily/weekly rolling metrics.
4. AI outputs: insights, recommendations, conversation logs with evidence.
5. Memory/context: goals, preferences, constraints, injury notes, schedule patterns.

### Garmin data model mapping
- Activity summary fields (distance, duration, elevation, avg HR, pace, calories, sport type)
- Daily wellness fields (RHR, HRV when available, stress, body battery, steps, calories)
- Sleep fields (duration, efficiency, stages when available)
- Readiness/recovery fields (training readiness, recovery time) with nullable handling.

### Strength training representation
- Session-level metadata: date, modality, RPE/global notes, source.
- Set-level details: exercise, reps, load, tempo/tag optional, unilateral flags, assist level.
- Derived per-exercise stats: estimated 1RM trend, volume trend, intensity distribution.

### Persistent memory/coaching context representation
- Structured JSON memory records with categories:
  - goals
  - priorities
  - constraints
  - injury/pain notes
  - preferred training days
  - preferred exercises
  - coaching style preferences
- Versioned and timestamped for explainability.

## 5. Sync Strategy

### Garmin ingestion
- `POST /api/sync/garmin` triggers ingestion through configured connector.
- Connector returns paginated records by data type and date range.

### Authentication and secrets
- Garmin credentials/tokens stored in backend env vars only.
- No tokens in frontend bundles or logs.
- Token refresh logic isolated in connector implementation.

### Incremental sync
- `sync_state` table stores per-stream cursor (`last_success_at`, `last_external_id`).
- Daily incremental sync fetches rolling overlap window (e.g., last 7 days) to capture updates.

### Cache strategy
- Ingestion response cache keyed by stream/date window/hash.
- TTL cache for expensive dashboard aggregations.

### Retry/resilience strategy
- Per-page retries with backoff and jitter.
- Partial-failure handling stores error metadata and continues unaffected streams.

### Deduplication
- Composite unique constraints (`source`, `external_id`, `user_id`).
- Raw payload hash checks prevent duplicate storage.

### Missing/partial data handling
- Nullable schema with defaults.
- Computations skip unavailable fields and return confidence/coverage.
- UI surfaces data coverage indicators instead of hiding uncertainty.

## 6. AI / Chat / Memory Design

### Retrieval architecture
1. Classify question intent (status/comparison/correlation/recommendation/planning).
2. Fetch relevant period aggregates + raw exemplars.
3. Pull user memory and constraints.
4. Build evidence bundle with explicit citations to internal record IDs.

### Memory strategy
- Long-term profile memory (`coach_memory` category records)
- Short-term conversation context (`chat_session`, `chat_message` tables)
- Memory update rules:
  - only persist user-confirmed preferences/facts
  - tag confidence
  - maintain audit trail

### How assistant uses real data
- Response prompt always includes structured evidence payload.
- Model must output observation list mapped to evidence IDs.
- Business layer validates each factual claim originates from evidence.

### Facts vs inference separation
- Response schema sections:
  - observed facts (database-grounded)
  - inferred interpretation (explicitly marked)
  - recommendation (actionable next step)
  - uncertainty (missing data caveats)

### Hallucination minimization
- Retrieval-only answer mode when data coverage is low.
- Confidence score from coverage + recency + signal consistency.
- Hard rule: do not output unsupported numeric claims.

### Recommendation generation
- Deterministic rule engine computes baseline recommendation candidates.
- LLM refines language and prioritization while constrained to candidate set + evidence.

## 7. Dashboard Plan

### Main dashboards
- Home/Executive
- Health
- Fitness/Performance
- Running
- Strength
- Correlations
- Unified Timeline
- Coach Chat

### Main views/widgets
- KPI strips, readiness/fatigue badges, trend deltas
- Rolling averages, zone distributions, block summaries
- PR tracker, plateau detector, acute/chronic load panels
- Insight cards with evidence links

### Filters
- global date range
- modality filter (all/running/strength/health)
- activity type and exercise filter
- rolling-window selector

### Drill-down flows
- KPI card -> detailed metric chart -> day/session list
- weekly chart -> week detail panel
- insight card -> underlying evidence records

### Comparison flows
- custom range vs previous range
- this week vs 4-week baseline
- month-over-month and block-over-block comparisons

## 8. Delivery Plan

### Phase 0: Technical design
- Deliver this design document.

### Phase 1: Foundations + runnable MVP
- Monorepo structure with web + api.
- DB schema and initialization.
- Garmin connector interface + mock connector.
- Strength import (CSV/JSON/manual API).
- Home dashboard + one health view + one performance view.
- Initial sync and derived metrics pipeline.

### Phase 2: Advanced dashboards and derived metrics
- Full health/running/strength/correlation dashboards.
- Timeline view.
- Expanded derived metrics and comparison endpoints.

### Phase 3: AI chat with retrieval and memory
- Chat UI and API.
- Retrieval context builder.
- Memory/profile persistence.
- Grounded response format with uncertainty handling.

### Phase 4: Coaching and planning
- Rule-based recommendation engine.
- Daily/tomorrow/weekly suggestions.
- Hybrid microcycle generator with fatigue-aware safeguards.

### Phase 5: UX polish and production-readiness
- Visual and interaction refinement.
- Error states, loading states, responsiveness.
- Documentation hardening, env examples, architecture notes.
- Test coverage improvements and deployment notes.

### Tradeoffs
- Phase 1 starts with mock Garmin connector for reliability; real connector implemented behind same interface.
- SQLite default prioritizes local-first setup over heavy infra.
- Initial AI uses deterministic evidence contracts before advanced autonomous behaviors.

### Known limitations
- Garmin field coverage varies by account/device and may leave gaps.
- AI recommendations are coaching guidance, not medical advice.
- Single-user focus in first release.
