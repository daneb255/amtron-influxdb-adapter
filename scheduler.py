#!/usr/bin/env python3
"""Long-running scheduler for the AMTRON adapter.

Runs both jobs inside a single container on fixed intervals:
  - current charging power every POWER_INTERVAL_SECONDS (default 300 = 5 min)
  - charge records         every RECORDS_INTERVAL_SECONDS (default 21600 = 6 h)

Jobs run sequentially in one loop, so they can never overlap. The records job
runs once on startup (catch-up for the last 6 hours) and then on its interval.
Handles SIGTERM/SIGINT for a graceful shutdown via 'docker stop'.

The one-shot scripts (amtron.py, amtron_power.py) remain usable for manual
single runs; this scheduler is the long-running default mode.
"""

import logging
import signal
import sys
import time
from datetime import datetime, timedelta

from amtron import get_charging_data, get_device_data
from amtron_power import get_charge_data
from influx_handler import write_to_influx_charge_data

logger = logging.getLogger(__name__)

POWER_INTERVAL_SECONDS = 5 * 60          # 5 minutes
RECORDS_INTERVAL_SECONDS = 6 * 60 * 60   # 6 hours
RECORDS_LOOKBACK = timedelta(hours=6)

_running = True


def _handle_signal(signum, _frame):
    global _running
    logger.info("Received signal %s, shutting down gracefully", signum)
    _running = False


def run_power_job(device_name: str) -> None:
    """Fetch the current charging power and write it to InfluxDB."""
    act_pwr = get_charge_data()
    if write_to_influx_charge_data(device_name, act_pwr):
        logger.info("Power job finished (act_pwr=%s)", act_pwr)


def run_records_job(device_name: str) -> None:
    """Fetch charge records for the last RECORDS_LOOKBACK and write them."""
    end = datetime.now()
    start = end - RECORDS_LOOKBACK
    get_charging_data(device_name, int(start.timestamp()), int(end.timestamp()))
    logger.info("Records job finished")


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    logger.info(
        "Scheduler started (power every %ss, records every %ss)",
        POWER_INTERVAL_SECONDS,
        RECORDS_INTERVAL_SECONDS,
    )

    device_name = ""
    last_records_run = None  # None forces the records job on the first cycle

    while _running:
        cycle_start = time.monotonic()

        # Resolve the device name once; retry on each cycle until it succeeds.
        if not device_name:
            device_name = get_device_data()
            if not device_name:
                logger.error("No device name yet, retrying next cycle")

        if device_name:
            try:
                run_power_job(device_name)
            except Exception as e:
                logger.error("Power job failed: %s", e)

            now = time.monotonic()
            if last_records_run is None or \
                    (now - last_records_run) >= RECORDS_INTERVAL_SECONDS:
                try:
                    run_records_job(device_name)
                except Exception as e:
                    logger.error("Records job failed: %s", e)
                last_records_run = time.monotonic()

        # Sleep until the next power cycle, waking regularly to notice signals.
        remaining = POWER_INTERVAL_SECONDS - (time.monotonic() - cycle_start)
        while _running and remaining > 0:
            step = min(1.0, remaining)
            time.sleep(step)
            remaining -= step

    logger.info("Scheduler stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
