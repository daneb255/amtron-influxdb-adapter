import os

import pytest


REQUIRED_VARS = [
    'AMTRON_URL', 'AMTRON_PIN1',
    'INFLUX_TOKEN', 'INFLUX_BUCKET', 'INFLUX_HOST', 'INFLUX_ORG',
]


def test_settings_loads_from_env():
    from core import settings
    assert settings.AMTRON_URL == os.environ['AMTRON_URL']
    assert settings.INFLUX_BUCKET == os.environ['INFLUX_BUCKET']


def test_settings_exposes_all_required_vars():
    from core import settings
    for var in REQUIRED_VARS:
        value = getattr(settings, var)
        assert value, f'{var} should be set'
        assert value != 'CHANGEME', f'{var} must not fall back to placeholder'


@pytest.mark.parametrize('missing', REQUIRED_VARS)
def test_require_raises_on_missing_var(monkeypatch, missing):
    """_require must raise RuntimeError instead of returning a placeholder
    when a variable is absent from the environment."""
    from core.settings import _require
    monkeypatch.delenv(missing, raising=False)
    with pytest.raises(RuntimeError, match=missing):
        _require(missing)


def test_require_returns_value_when_present(monkeypatch):
    from core.settings import _require
    monkeypatch.setenv('MY_TEST_VAR', 'hello')
    assert _require('MY_TEST_VAR') == 'hello'
