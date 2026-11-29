#!/usr/bin/env python3
"""Generate validated hypertable DDL from a table spec.

Offline pattern from the ZQM Computing cookbook series. Uses bundled sample
data only: no credentials, network calls, or upstream tool binaries.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any

SAMPLE: Any = {"table":"sensor_readings","time_column":"observed_at","chunk_interval":"7 days"}


def pattern(data: Any) -> dict:
    """Return a flat, JSON-serializable record from the sample input."""
    table = data.get("table", "")
    column = data.get("time_column", "")
    interval = data.get("chunk_interval", "")
    identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
    if not (identifier.match(table) and identifier.match(column)):
        return {"valid": False, "ddl": ""}
    ddl = f"SELECT create_hypertable('{table}', '{column}', chunk_time_interval => INTERVAL '{interval}');"
    return {"valid": True, "ddl": ddl}


if __name__ == "__main__":
    print(json.dumps(pattern(SAMPLE), indent=2, sort_keys=True))
