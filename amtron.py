import logging
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

from core.settings import AMTRON_URL, AMTRON_PIN1
from influx_handler import write_to_influx_charge_records

logger = logging.getLogger(__name__)

HTTP_TIMEOUT = 10
MAX_READ_PAGES = 500  # safety limit for ChargeRecords pagination


def get_device_data() -> str:
    try:
        url = f'{AMTRON_URL}/MHCP/1.0/DevInfo'
        headers = {
            'Accept': 'application/json'
        }
        params = {
            'DevKey': AMTRON_PIN1
        }
        r = requests.get(url, headers=headers, params=params, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            data = r.json()
            logger.info('Successfully got device information')
            return data['DevName']
        logger.error(
            f'Cannot get device information from {AMTRON_URL} '
            f'(status {r.status_code})'
        )
        return ''

    except Exception as e:
        logger.error(f'Error getting device information: {e}')
        return ''


def _fetch_all_transactions(start: int, end: int) -> list:
    """Fetch all charge records via the stateful MHCP Open/Read/Close protocol.

    State=Open reserves the read session on the device. Each State=Read
    returns up to 10 records; subsequent reads return the next batch, so we
    paginate until a read comes back empty. State=Close releases the session
    lock and is always sent, even on error, so the device is not left locked.
    """
    url = f'{AMTRON_URL}/MHCP/1.0/ChargeRecords'
    headers = {
        'Accept': 'application/json'
    }
    base_params = {
        'DevKey': AMTRON_PIN1,
        'Start': start,
        'End': end,
    }
    transactions = []

    try:
        open_params = {**base_params, 'State': 'Open'}
        r = requests.get(url, headers=headers, params=open_params,
                         timeout=HTTP_TIMEOUT)
        r.raise_for_status()

        for _ in range(MAX_READ_PAGES):
            read_params = {**base_params, 'State': 'Read'}
            r = requests.get(url, headers=headers, params=read_params,
                             timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            batch = r.json().get('Transactions', [])
            if not batch:
                break
            transactions.extend(batch)
    finally:
        try:
            close_params = {**base_params, 'State': 'Close'}
            requests.get(url, headers=headers, params=close_params,
                         timeout=HTTP_TIMEOUT)
        except Exception:
            pass

    return transactions


def get_charging_data(d_name: str, start: int, end: int) -> tuple:
    try:
        amt_wh = 0.0
        charging_costs = 0.0

        transactions = _fetch_all_transactions(start, end)
        logger.info(f'Fetched {len(transactions)} charge record(s)')

        for transaction in transactions:
            if transaction.get('Stop'):
                tx_start = datetime.fromtimestamp(transaction['Start'],
                                                  tz=timezone.utc)
                tx_stop = transaction['Stop']
                tx_wh = round(float(transaction['ChgNrg']) / 1000, 1)
                tx_costs = transaction['ChgCosts'] / 1000
                amt_wh += tx_wh
                charging_costs += tx_costs
                duration = int(tx_stop - transaction['Start'])
                write_to_influx_charge_records(
                    d_name, transaction['Uid'], tx_start,
                    tx_stop, duration, tx_wh, tx_costs
                )
        return amt_wh, charging_costs

    except Exception as e:
        logger.error(f'Error getting charging data: {e}')
        return 0.0, 0.0


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s'
    )

    end_datetime = datetime.now()
    start_datetime = end_datetime - timedelta(hours=6)

    unixtime_start = int(time.mktime(start_datetime.timetuple()))
    unixtime_end = int(time.mktime(end_datetime.timetuple()))

    device_name = get_device_data()
    if not device_name:
        logger.error('Aborting: could not determine device name')
        sys.exit(1)

    get_charging_data(device_name, unixtime_start, unixtime_end)
    sys.exit(0)
