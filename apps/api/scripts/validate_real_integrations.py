from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path
import argparse

from app.core.config import get_settings


def fail(message: str) -> None:
    print(f'[validate] ERROR: {message}')
    sys.exit(1)


def ok(message: str) -> None:
    print(f'[validate] OK: {message}')


def check_garmin() -> None:
    settings = get_settings()
    connector = settings.garmin_connector
    if connector != 'garmin_connect':
        fail('GARMIN_CONNECTOR must be garmin_connect for real Garmin integration.')

    username = settings.garmin_username
    password = settings.garmin_password
    tokenstore = Path(os.path.expanduser(settings.garmin_tokenstore or '~/.garth'))
    tokenstore_ready = (
        tokenstore.is_dir()
        and (tokenstore / 'oauth1_token.json').exists()
        and (tokenstore / 'oauth2_token.json').exists()
    )

    if not tokenstore_ready and (not username or not password):
        fail(
            'Garmin auth missing. Configure GARMIN_TOKENSTORE with valid oauth tokens '
            'or GARMIN_USERNAME/GARMIN_PASSWORD.'
        )

    try:
        from app.services.connectors.garmin_connect import GarminConnectConnector

        bundle = GarminConnectConnector().fetch(date.today() - timedelta(days=2), date.today())
        ok(
            f'Garmin connector fetched data: activities={len(bundle.activities)}, '
            f'health={len(bundle.daily_health)}, sleep={len(bundle.sleep)}, readiness={len(bundle.readiness)}'
        )
    except Exception as exc:  # noqa: BLE001
        fail(f'Garmin live fetch failed: {exc}')


def check_openai() -> None:
    settings = get_settings()
    provider = settings.ai_provider
    if provider != 'openai':
        fail('AI_PROVIDER must be openai for real model integration.')

    key = settings.openai_api_key
    if not key:
        fail('OPENAI_API_KEY is required.')

    model = settings.openai_model

    try:
        from openai import OpenAI

        client = OpenAI(api_key=key)
        response = client.responses.create(
            model=model,
            input='Return only: ok',
            max_output_tokens=5,
        )
        text = (response.output_text or '').strip().lower()
        if 'ok' not in text:
            fail(f'OpenAI responded unexpectedly: {text!r}')
        ok(f'OpenAI connectivity works with model {model}.')
    except Exception as exc:  # noqa: BLE001
        fail(f'OpenAI validation failed: {exc}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Validate real Garmin and/or OpenAI integrations.')
    parser.add_argument('--garmin-only', action='store_true', help='Validate only Garmin integration.')
    parser.add_argument('--openai-only', action='store_true', help='Validate only OpenAI integration.')
    args = parser.parse_args()

    if args.garmin_only and args.openai_only:
        fail('Use either --garmin-only or --openai-only, not both.')

    if args.garmin_only:
        check_garmin()
        ok('Garmin integration validated successfully.')
        return

    if args.openai_only:
        check_openai()
        ok('OpenAI integration validated successfully.')
        return

    check_garmin()
    check_openai()
    ok('Real integrations validated successfully.')


if __name__ == '__main__':
    main()
