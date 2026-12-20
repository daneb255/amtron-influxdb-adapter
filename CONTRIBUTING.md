# Contributing to amtron-influxdb-adapter

Thanks for your interest in contributing! This project is a small hobby
adapter, so keep changes focused and pragmatic.

## Development setup

Requirements: Python 3.14 and [pipenv](https://pipenv.pypa.io/).

```bash
git clone git@github.com:daneb255/amtron-influxdb-adapter.git
cd amtron-influxdb-adapter
pipenv install --dev
cp core/.env-example core/.env   # fill in your values for manual runs
```

## Running checks

Before submitting a pull request, make sure all checks pass:

```bash
pipenv run flake8     # lint (config in .flake8)
pipenv run pytest     # tests (config in pytest.ini)
```

Both must be clean. The same checks run in CI on every push and pull request.

## Running the adapter locally

```bash
pipenv run python amtron.py         # charge records (last 6 hours)
pipenv run python amtron_power.py   # current charging power
```

Both scripts read configuration from environment variables or `core/.env`
(see `core/.env-example`). They exit with code 0 on success and 1 on failure
and log to stdout.

## Making changes

- Create a feature branch from `main`.
- Keep the code style consistent (see `.editorconfig` and `.flake8`).
- Add or update tests for any behavior you change. The ChargeRecords
  Open/Read/Close pagination in `amtron.py` is covered by mocks — extend
  those tests rather than bypassing them.
- Update `README.md` and `CHANGELOG.md` if you change behavior or usage.

## Commit messages

Use clear, imperative commit messages, e.g.:

```
fix: paginate ChargeRecords reads until empty batch
add: pytest suite for parsing and pagination
```

## Pull requests

- Describe what changed and why.
- Reference any related issue.
- Make sure CI is green before requesting a review.

## Reporting bugs

Please use the bug report issue template and include:
- the AMTRON model and firmware version,
- the adapter version / commit you are running,
- relevant log output (remove pins, tokens and IPs).
