from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.connectors import garmin_connect as connector_module
from app.services.connectors.garmin_connect import GarminConnectConnector


class _FakeGarmin:
    last_instance: '_FakeGarmin | None' = None

    def __init__(self, username: str | None, password: str | None) -> None:
        self.username = username
        self.password = password
        self.login_calls: list[tuple[tuple, dict]] = []
        _FakeGarmin.last_instance = self

    def login(self, *args, **kwargs) -> None:
        self.login_calls.append((args, kwargs))


def _patch_settings(monkeypatch: pytest.MonkeyPatch, **kwargs) -> None:
    defaults = {
        'garmin_username': None,
        'garmin_password': None,
        'garmin_tokenstore': None,
    }
    defaults.update(kwargs)
    monkeypatch.setattr(connector_module, 'get_settings', lambda: SimpleNamespace(**defaults))


def _patch_garmin_module(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = SimpleNamespace(Garmin=_FakeGarmin)
    monkeypatch.setitem(sys.modules, 'garminconnect', fake_module)


def test_connector_prefers_tokenstore_when_present(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tokenstore = tmp_path / '.garth'
    tokenstore.mkdir(parents=True, exist_ok=True)
    (tokenstore / 'oauth1_token.json').write_text('{}', encoding='utf-8')
    (tokenstore / 'oauth2_token.json').write_text('{}', encoding='utf-8')

    _patch_settings(
        monkeypatch,
        garmin_username=None,
        garmin_password=None,
        garmin_tokenstore=str(tokenstore),
    )
    _patch_garmin_module(monkeypatch)

    connector = GarminConnectConnector()
    connector._client()

    assert _FakeGarmin.last_instance is not None
    assert _FakeGarmin.last_instance.login_calls == [
        ((), {'tokenstore': str(tokenstore)}),
    ]


def test_connector_uses_credentials_when_tokenstore_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_settings(
        monkeypatch,
        garmin_username='athlete@example.com',
        garmin_password='secret',
        garmin_tokenstore='/tmp/missing-tokenstore',
    )
    _patch_garmin_module(monkeypatch)

    connector = GarminConnectConnector()
    connector._client()

    assert _FakeGarmin.last_instance is not None
    assert _FakeGarmin.last_instance.username == 'athlete@example.com'
    assert _FakeGarmin.last_instance.password == 'secret'
    assert _FakeGarmin.last_instance.login_calls == [((), {})]


def test_connector_raises_when_no_auth_available(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_settings(
        monkeypatch,
        garmin_username=None,
        garmin_password=None,
        garmin_tokenstore='/tmp/missing-tokenstore',
    )
    _patch_garmin_module(monkeypatch)

    connector = GarminConnectConnector()

    with pytest.raises(RuntimeError, match='Garmin authentication missing'):
        connector._client()
