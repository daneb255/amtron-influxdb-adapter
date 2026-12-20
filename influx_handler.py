import logging
from datetime import datetime, timezone

import influxdb_client

from influxdb_client.client.write_api import SYNCHRONOUS
from core.settings import INFLUX_TOKEN, INFLUX_BUCKET, INFLUX_HOST, INFLUX_ORG

logger = logging.getLogger(__name__)

_client = None


def _get_client() -> influxdb_client.InfluxDBClient:
    global _client
    if _client is None:
        _client = influxdb_client.InfluxDBClient(
            url=INFLUX_HOST,
            token=INFLUX_TOKEN,
            org=INFLUX_ORG
        )
    return _client


def write_to_influx_charge_records(device_name: str, rfid_tag: str, start: datetime,
                                   end: int, duration: int, wh: float, costs: float) -> bool:
    try:
        client = _get_client()

        data = [
            {
                "measurement": "amtron_charge_records",
                "tags": {
                    "device_id": device_name,
                    "rfid_tag": rfid_tag
                },
                "time": start,
                "fields": {
                    "end": end,
                    "duration": duration,
                    "wh": wh,
                    "costs": costs
                }
            }
        ]
        write_api = client.write_api(write_options=SYNCHRONOUS)
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=data)
        logger.info("Successfully wrote charge record to influx")
        return True
    except Exception as e:
        logger.error(f"Cannot write charge record to influx: {e}")
        return False


def write_to_influx_charge_data(device_name: str, act_pwr: float) -> bool:
    try:
        client = _get_client()

        data = [
            {
                "measurement": "amtron_charge_data",
                "tags": {
                    "device_id": device_name
                },
                "time": datetime.now(tz=timezone.utc),
                "fields": {
                    "act_pwr": act_pwr
                }
            }
        ]
        write_api = client.write_api(write_options=SYNCHRONOUS)
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=data)
        logger.info("Successfully wrote charge data to influx")
        return True
    except Exception as e:
        logger.error(f"Cannot write charge data to influx: {e}")
        return False
