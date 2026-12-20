# Security Policy

## Supported versions

Only the latest commit on `main` (and the corresponding Docker image) is
supported. Please update before reporting an issue.

## Reporting a vulnerability

This adapter handles sensitive values: the AMTRON device pin and the
InfluxDB token. If you discover a security issue, please report it
privately instead of opening a public issue.

- Open a [private vulnerability report](https://github.com/daneb255/amtron-influxdb-adapter/security/advisories/new)
  on GitHub, or
- contact the maintainer directly via the email listed on the GitHub profile
  (@daneb255).

Please do **not** include real pins, tokens, or internal IP addresses in any
report. Describe the issue and include redacted logs.

## Security notes for operators

- Keep `core/.env` out of version control (it is gitignored and
  dockerignored). Never commit real credentials.
- The AMTRON MHCP API is plain HTTP and unauthenticated beyond the device
  pin. Run the adapter only on a trusted local network, or put the wallbox
  behind the provided nginx reverse proxy and restrict access.
- Treat the InfluxDB token as a secret; use a token with write-only access
  to a dedicated bucket where possible.
