# Garmin4U API

FastAPI backend for Garmin4U.

## Run

```bash
cp .env.example .env
pip3 install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Seed demo data

```bash
PYTHONPATH=. python3 scripts/seed_demo.py
```

## Garmin real auth (token store)

```bash
PYTHONPATH=. python3 scripts/garmin_auth.py
```

## Test

```bash
python3 -m pytest tests -q
```
