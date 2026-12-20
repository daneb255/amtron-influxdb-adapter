import os
import sys
from pathlib import Path

# Ensure project root is importable and env vars are set BEFORE any
# application module is imported (core/settings.py fails fast on missing vars).
sys.path.insert(0, str(Path(__file__).parent))

os.environ.setdefault('AMTRON_URL', 'http://amtron.test')
os.environ.setdefault('AMTRON_PIN1', '1234')
os.environ.setdefault('INFLUX_TOKEN', 'test-token')
os.environ.setdefault('INFLUX_BUCKET', 'test-bucket')
os.environ.setdefault('INFLUX_HOST', 'http://influx.test:8086')
os.environ.setdefault('INFLUX_ORG', 'test-org')


class MockResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, json_data, status_code=200):
        self._json_data = json_data
        self.status_code = status_code

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f'HTTP {self.status_code}')
