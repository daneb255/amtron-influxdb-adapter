import logging
import sys

import requests

from core.settings import AMTRON_URL, AMTRON_PIN1
from influx_handler import write_to_influx_charge_data
from amtron import get_device_data

logger = logging.getLogger(__name__)

HTTP_TIMEOUT = 10


def get_charge_data() -> float:
    try:
        url = f'{AMTRON_URL}/MHCP/1.0/ChargeData'
        headers = {
            'Accept': 'application/json'
        }
        params = {
            'DevKey': AMTRON_PIN1
        }
        r = requests.get(url, headers=headers, params=params, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            data = r.json()
            logger.info('Successfully got charge data')
            return float(data['ActPwr'])
        logger.error(
            f'Cannot get charge data from {AMTRON_URL} '
            f'(status {r.status_code})'
        )
        return 0.0

    except Exception as e:
        logger.error(f'Error getting charge data: {e}')
        return 0.0


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s'
    )

    device_name = get_device_data()
    if not device_name:
        logger.error('Aborting: could not determine device name')
        sys.exit(1)

    act_pwr = get_charge_data()
    if write_to_influx_charge_data(device_name, act_pwr):
        sys.exit(0)
    sys.exit(1)
