.PHONY: api-install web-install install api-dev web-dev seed api-test smoke web-build regression up down status validate-real validate-garmin validate-openai garmin-auth sync

api-install:
	cd apps/api && \
	python3 -m venv .venv && \
	. .venv/bin/activate && \
	pip install -r requirements.txt

web-install:
	cd apps/web && npm install

install: api-install web-install

api-dev:
	cd apps/api && . .venv/bin/activate && uvicorn app.main:app --reload --port 8000

web-dev:
	cd apps/web && npm run dev

seed:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/seed_demo.py

api-test:
	cd apps/api && . .venv/bin/activate && python3 -m pytest tests -q

smoke:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/smoke_check.py

web-build:
	cd apps/web && npm run build

regression: api-test smoke web-build

up:
	./scripts/dev-up.sh

down:
	./scripts/dev-stop.sh

status:
	./scripts/dev-status.sh

validate-real:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/validate_real_integrations.py

validate-garmin:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/validate_real_integrations.py --garmin-only

validate-openai:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/validate_real_integrations.py --openai-only

garmin-auth:
	cd apps/api && . .venv/bin/activate && PYTHONPATH=. python3 scripts/garmin_auth.py

sync:
	./scripts/trigger-sync.sh
