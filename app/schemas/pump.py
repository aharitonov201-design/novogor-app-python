from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class ParsedPump:
    name: str
    station_name: str
    status_name: str
    date_vibro_diagnostic: date
    note: str = ""
