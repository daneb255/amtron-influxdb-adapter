import os
from pathlib import Path

from dotenv import load_dotenv

env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)


def _require(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(
            f'Missing required environment variable: {key} '
            f'(see core/.env-example)'
        )
    return value


AMTRON_URL = _require('AMTRON_URL')
AMTRON_PIN1 = _require('AMTRON_PIN1')

INFLUX_TOKEN = _require('INFLUX_TOKEN')
INFLUX_BUCKET = _require('INFLUX_BUCKET')
INFLUX_HOST = _require('INFLUX_HOST')
INFLUX_ORG = _require('INFLUX_ORG')
