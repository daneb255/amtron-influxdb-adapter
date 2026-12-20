# amtron-influxdb-adapter

Unofficial Python adapter for **MENNEKES AMTRON®** wallboxes that writes
charging data to **InfluxDB v2** for monitoring and dashboards with
**Grafana**, and for smart-home integration.

> **Use at your own risk.** This project is not affiliated with or endorsed
> by MENNEKES.

![grafana dashboard](img/grafana_dashboard.png)

## Features

- Reads charge records (sessions) and current charging power from the AMTRON
  MHCP API and writes them to InfluxDB v2.
- Correctly paginates the stateful `ChargeRecords` Open/Read/Close protocol.
- Built-in scheduler runs both jobs in a single long-running container
  (power every 5 min, records every 6 h) — no host cron required.
- One-shot scripts remain available for manual single runs.
- Timezone-aware UTC timestamps, structured logging, proper exit codes.

## Requirements

1. Raspberry Pi with Raspbian or any other server
2. InfluxDB v2 (with a bucket and a write token)
3. Docker
4. An reachable AMTRON wallbox on the network
5. Optional: nginx as a reverse proxy for the AMTRON (config in `nginx/amtron`)

## Quick start

```bash
git clone git@github.com:daneb255/amtron-influxdb-adapter.git
cd amtron-influxdb-adapter
cp core/.env-example core/.env   # fill in your values
docker build -t amtron-influxdb-adapter .
```

### Configuration

Copy `core/.env-example` to `core/.env` (or pass environment variables) and
fill in:

| Variable       | Description                                  |
| -------------- | -------------------------------------------- |
| `AMTRON_URL`   | Base URL of the wallbox, e.g. `http://IP`    |
| `AMTRON_PIN1`  | Device pin (DevKey)                          |
| `INFLUX_HOST`  | InfluxDB URL, e.g. `http://localhost:8086`   |
| `INFLUX_TOKEN` | InfluxDB write token                         |
| `INFLUX_BUCKET`| InfluxDB bucket                              |
| `INFLUX_ORG`   | InfluxDB organization                        |

The adapter fails fast with a clear error if any of these are missing.

### Run with Docker Compose (recommended)

The included `compose.yaml` runs the adapter as a **long-running scheduler**
container. It executes both jobs automatically — current power every 5 minutes
and charge records every 6 hours (plus once on startup) — so no host cron is
needed.

```bash
docker compose up -d             # start the scheduler
docker compose logs -f amtron    # follow what it does
docker compose stop amtron       # graceful shutdown (SIGTERM)
```

InfluxDB and Grafana are optional, independently startable add-ons (each behind
its own profile):

```bash
docker compose --env-file core/.env --profile influxdb up -d   # InfluxDB v2
docker compose --env-file core/.env --profile grafana  up -d   # Grafana
```

The adapter reads `core/.env` automatically. The `--env-file core/.env` flag is
only needed for the optional services so their `${...}` values resolve. To make
the adapter use the bundled InfluxDB, set `INFLUX_HOST=http://influxdb:8086` in
`core/.env`.

### Manual one-shot runs

The individual scripts can still be run once, e.g. for testing:

```bash
docker compose run --rm amtron python amtron.py          # charge records
docker compose run --rm amtron python amtron_power.py    # current power
```

Both exit with code `0` on success and `1` on failure and log to stdout.

### Run via host cron (legacy)

If you prefer host cron over the built-in scheduler, run the one-shot scripts:

```
0 */6 * * * docker run --rm --env-file /path/to/.env amtron-influxdb-adapter python amtron.py >> /var/log/amtron.log 2>&1
*/5 * * * * docker run --rm --env-file /path/to/.env amtron-influxdb-adapter python amtron_power.py >> /var/log/amtron.log 2>&1
```

Redirecting to a logfile (instead of `/dev/null`) keeps failures visible.

## Development

Requires Python 3.14 and [pipenv](https://pipenv.pypa.io/).

```bash
pipenv install --dev     # install dependencies
pipenv run flake8        # lint
pipenv run pytest        # tests
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow. Runtime
dependencies for the Docker image are pinned in `requirements.txt`
(generated from `Pipfile.lock` via `pipenv requirements`).

## Project structure

```
scheduler.py       # long-running scheduler (power every 5 min, records every 6 h)
amtron.py           # charge records -> InfluxDB (MHCP ChargeRecords)
amtron_power.py     # current power  -> InfluxDB (MHCP ChargeData)
influx_handler.py   # InfluxDB v2 write helpers
core/settings.py    # configuration (env vars / .env), fails fast
fake_data/          # scripts to generate synthetic data for dashboards
nginx/amtron        # optional reverse-proxy config
grafana/            # example Grafana dashboard
postman/            # Postman collection for the MHCP API
tests/              # pytest suite
```

## Security

The adapter handles the wallbox pin and an InfluxDB token. See
[SECURITY.md](SECURITY.md) for reporting vulnerabilities and operator
recommendations. Never commit real credentials — `core/.env` is gitignored.

## License

[MIT](LICENSE) — see the [LICENSE](LICENSE) file.

## Acknowledgements

- [AMTRON devices](https://www.chargeupyourday.de/ps/amtron/)
- Thanks to [lephisto](https://github.com/lephisto/amtron) for the
  reverse-engineered AMTRON MHCP API documentation.
