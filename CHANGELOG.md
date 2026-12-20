# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed
- Upgrade to Python 3.14 (3.9 is end-of-life) and `python:3.14-slim` base image.
- Update dependencies: requests 2.32.5 (fixes CVE-2023-32681), urllib3 2.8.1,
  influxdb-client 1.50.0, python-dotenv 1.2.4, flake8 7.5.0.
- Docker image now installs via `pip` + `requirements.txt` instead of pipenv.
- Replace `print()` with the `logging` module; scripts exit 0 on success,
  1 on failure so cron can detect errors.
- Write timezone-aware UTC timestamps to InfluxDB.
- `core/settings.py` fails fast with a clear error on missing configuration
  instead of silently using `CHANGEME` placeholders.
- Reuse a single InfluxDB client instead of leaking one per call.

### Fixed
- ChargeRecords: paginate `State=Read` until an empty batch. Previously only
  the first 10 records were fetched and the rest silently dropped.
- ChargeRecords: always send `State=Close` (in a `finally`) so the device
  session lock is released even on error.
- `amtron_power.py`: no more `ValueError: float('')` crash on wallbox errors.
- `duration` now uses total seconds (previously ignored days).
- `fake_data/charge_data.py`: fixed call with wrong number of arguments.

### Added
- `scheduler.py`: long-running scheduler that runs both jobs in a single
  container (power every 5 min, records every 6 h plus once on startup), with
  graceful shutdown on SIGTERM/SIGINT. Removes the need for host cron.
- `compose.yaml`: adapter as primary long-running service; InfluxDB and
  Grafana as optional, independently startable profile services.
- Pytest suite (32 tests) covering pagination, parsing, UTC timestamps,
  error handling, config validation and the scheduler jobs.
- `.flake8` config, `.editorconfig`, CI workflow, issue/PR templates,
  `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`.

## [1.1] - 2023-04

### Changed
- Switch to InfluxDB v2.

## [1.0] - 2023

### Added
- Initial release: read AMTRON charge data and write to InfluxDB.
