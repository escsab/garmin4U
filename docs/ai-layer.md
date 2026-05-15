# AI Layer and Grounding Design

## Overview
The AI coaching layer is retrieval-first and evidence-gated. It does not answer from generic latent knowledge alone. Each response is built from stored metrics, sessions, health data, and persistent coaching memory.

## Components
- `app/services/ai/retrieval.py`
  - builds 7-day and 30-day context bundles
  - includes running/strength volumes, recovery markers, load metrics, and memory snippets
- `app/services/ai/provider.py`
  - `MockAIProvider`: deterministic fallback with strict observation/inference separation
  - `OpenAIProvider`: optional model adapter (`AI_PROVIDER=openai`) with JSON contract output
- `app/services/ai/chat_service.py`
  - manages chat sessions/messages
  - stores explicit user profile statements into `coach_memory`
  - persists structured assistant payloads: observed facts, inferred points, recommendations, uncertainty

## Grounding Contract
Each coach response includes:
1. `observed_facts`: direct facts from persisted data.
2. `inferred_points`: interpreted conclusions derived from observed signals.
3. `recommendations`: actionable next steps bounded by observed data.
4. `uncertainty`: explicit data gaps and confidence caveats.

## Hallucination Controls
- Retrieval context is always generated before response creation.
- Factual payload is persisted for post-hoc inspection.
- Missing metric coverage triggers uncertainty statements.
- Rule-based recommendation engine can run independently of LLM availability.

## Planned Improvements
- Add citation IDs from source rows for every factual statement.
- Add confidence scoring per recommendation dimension.
- Add vector retrieval over historical timeline events and notes.
- Add policy checks that reject unsupported numeric claims.
