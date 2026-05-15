# Real Integrations: Garmin + OpenAI

## 1. Garmin real sync

The API supports real Garmin sync via `garminconnect`.

### Option A (recommended): persistent token store (no plain password on each sync)

Run interactive login once:

```bash
make garmin-auth
```

This writes Garmin OAuth tokens to `GARMIN_TOKENSTORE` (default `~/.garth`).

Then configure `apps/api/.env`:

```env
GARMIN_CONNECTOR=garmin_connect
GARMIN_TOKENSTORE=~/.garth
```

### Option B: direct credentials
In `apps/api/.env`:

```env
GARMIN_CONNECTOR=garmin_connect
GARMIN_USERNAME=your_garmin_email
GARMIN_PASSWORD=your_garmin_password
GARMIN_TOKENSTORE=~/.garth
```

### Validate Garmin session (MCP)
This workspace has Garmin MCP tools enabled.

- `check_session` verifies if MCP session is still valid.
- If invalid, run the `garmin_login` flow and then re-run `check_session`.

Current status at the time of this update: session invalid (401), requires re-login.

### Sync endpoint
With API running:

```bash
START=2026-01-01 END=2026-05-12 make sync
```

Tip: start services without demo seed when validating real data:

```bash
SEED_ON_BOOT=0 make up
```

## 2. OpenAI real coaching responses

### Configure
In `apps/api/.env`:

```env
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-5.4-mini
```

### Verify
Call chat endpoint:

```bash
curl -X POST http://127.0.0.1:8000/api/coach/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"How did my last week go?"}'
```

If key/model are valid, responses will come from OpenAI with the grounded JSON contract.

## 3. Regression gate before any change
Run this before and after relevant code changes:

```bash
make regression
```

This runs:
- backend unit tests
- API smoke checks
- frontend production build
