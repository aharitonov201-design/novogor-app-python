from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class ParsedRequest:
    request_number: int
    source_kind: str
    source_sheet: str
    request_type: str | None = None
    system_type: str | None = None
    locality: str | None = None
    department: str | None = None
    responsibility_zone: str | None = None
    request_date: date | None = None
    closed_date: date | None = None
    due_date: date | None = None
    ownership: str | None = None
    pipeline_year: str | None = None
    address: str | None = None
    manifestation: str | None = None
    consequences: str | None = None
    repair_group: str | None = None
    diameter: str | None = None
    material: str | None = None
    inventory_number: str | None = None
    journal_number: str | None = None
    damage_type: str | None = None
    applicant: str | None = None
    note: str | None = None
    regime_object: str | None = None
    equipment_type: str | None = None
    equipment_number: str | None = None
    work_type: str | None = None
    damage_reason: str | None = None

