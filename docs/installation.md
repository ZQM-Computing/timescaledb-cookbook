# Installation

## Current offline pattern

The current runnable example generates TimescaleDB hypertable DDL as text. It uses only the Python standard library; PostgreSQL, TimescaleDB, PostGIS, credentials, and network access are **not required** to run this offline pattern.

Requirements:
- Python 3.11 or newer.
- Git, to clone the repository.
- No third-party Python packages.

Create an isolated environment and verify Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
python --version
python examples/pattern.py
python -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python examples/pattern.py
python -m unittest discover -s tests -v
```

Expected: the example prints JSON containing a validated hypertable DDL statement. This does not connect to PostgreSQL or execute the DDL.

## Optional live database work

Future live patterns require PostgreSQL 17 with a compatible TimescaleDB extension. PostGIS is required only for spatial/time-series examples. Install PostgreSQL and the matching TimescaleDB package using the official vendor instructions for your OS and PostgreSQL major version. Do not assume the extension is installed just because the server is running.

Verify the server and extension from an authorized local development database:

```bash
psql --version
psql "$DATABASE_URL" -c "SELECT version();"
psql "$DATABASE_URL" -c "SELECT extname, extversion FROM pg_extension WHERE extname IN ('timescaledb','postgis') ORDER BY extname;"
```

Do not place credentials in shell history or commit a DATABASE_URL. Do not run migrations or execute generated DDL against production. Current repository status: **offline pattern only; live database integration not implemented or verified**.

## Cleanup

Deactivate the virtual environment with `deactivate`; remove only the repository-local `.venv` if desired. No database, service, or persistent data is created by the offline example.
