# Current Limitations and Next Steps

## Current limitations
- Garmin Connect adapter is implemented on top of `garminconnect`, but API shape differences across versions/accounts may require connector tuning for full field coverage.
- No authentication layer yet (single-user local-first design).
- No migration framework wiring yet (schema auto-creation via SQLModel metadata).
- AI retrieval is rule-enhanced but not yet citation-anchored to row IDs.

## Priority next steps
1. Implement production Garmin connector with token refresh and backoff.
2. Add Alembic migrations and schema evolution tooling.
3. Add API auth and role boundaries for multi-user expansion.
4. Add source-row citation IDs and confidence metrics to chat responses.
5. Expand tests for sync dedup, derived metrics, and recommendation safety rules.
