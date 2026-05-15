from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    client = TestClient(app)

    endpoints = [
        ('GET', '/healthz', None),
        ('POST', '/api/sync/garmin', {'start_date': (date.today() - timedelta(days=7)).isoformat(), 'end_date': date.today().isoformat()}),
        ('GET', '/api/dashboard/home', None),
        ('GET', '/api/dashboard/today', None),
        ('GET', '/api/dashboard/health', None),
        ('GET', '/api/dashboard/performance', None),
        ('GET', '/api/dashboard/running', None),
        ('GET', '/api/dashboard/strength', None),
        ('GET', '/api/dashboard/correlations', None),
        ('GET', '/api/dashboard/timeline', None),
        ('GET', '/api/coach/recommendations', None),
        ('GET', '/api/coach/microcycle', None),
        ('GET', '/api/coach/analysis/week', None),
        ('POST', '/api/coach/chat', {'message': 'How did my last week go?'}),
    ]

    for method, path, payload in endpoints:
        if method == 'GET':
            response = client.get(path)
        else:
            response = client.post(path, json=payload)
        if response.status_code >= 400:
            raise RuntimeError(f'{method} {path} failed with {response.status_code}: {response.text}')

    print('Smoke check passed.')


if __name__ == '__main__':
    main()
