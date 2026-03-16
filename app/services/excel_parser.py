from __future__ import annotations

import logging
from datetime import date, datetime
from io import BytesIO
from typing import Any

from openpyxl import load_workbook

from app.schemas import ParsedRequest
from app.text_utils import clean_excel_text

logger = logging.getLogger(__name__)


class ExcelRequestParser:
    _NETWORK_SKIP_LABELS = {
        "",
        "№ заявки",
        "тип заявки",
        "тип системы",
        "нас. пункт",
        "подразделение",
    }

    def parse_attachment(self, part: Any) -> list[ParsedRequest]:
        if part.get_content_disposition() != "attachment":
            return []

        filename = (part.get_filename() or "").lower()
        if filename and not filename.endswith(".xlsx"):
            return []

        payload = part.get_payload(decode=True)
        if not payload:
            return []

        return self.parse_workbook(payload)

    def parse_workbook(self, payload: bytes) -> list[ParsedRequest]:
        workbook = load_workbook(BytesIO(payload), data_only=True)
        try:
            parsed_requests: list[ParsedRequest] = []
            for sheet in workbook.worksheets:
                normalized_title = self._normalize_text(sheet.title)
                if "отчет по сетям" in normalized_title:
                    parsed_requests.extend(self._parse_network_sheet(sheet))
                elif "отчет по режимным объектам" in normalized_title:
                    parsed_requests.extend(self._parse_regime_sheet(sheet))
            if not parsed_requests:
                logger.warning("Skipping unsupported Excel attachment: no request rows found.")
            return parsed_requests
        finally:
            workbook.close()

    def _parse_network_sheet(self, sheet: Any) -> list[ParsedRequest]:
        rows = list(sheet.iter_rows(values_only=True))
        current_system_type: str | None = None
        current_locality: str | None = None
        current_department: str | None = None
        parsed_requests: list[ParsedRequest] = []
        row_index = 0

        while row_index < len(rows):
            row = rows[row_index]
            first_value = row[0] if row else None
            label = self._normalize_text(first_value)

            if label == "тип системы":
                current_system_type = self._as_text(row[1] if len(row) > 1 else None)
                row_index += 1
                continue
            if label == "нас. пункт":
                current_locality = self._as_text(row[1] if len(row) > 1 else None)
                row_index += 1
                continue
            if label == "подразделение":
                current_department = self._as_text(row[1] if len(row) > 1 else None)
                row_index += 1
                continue

            if self._is_request_number(first_value):
                detail_row = rows[row_index + 1] if row_index + 1 < len(rows) else tuple()
                if not self._is_network_detail_row(detail_row):
                    detail_row = tuple()
                else:
                    row_index += 1

                parsed_requests.append(
                    ParsedRequest(
                        request_number=int(first_value),
                        source_kind="network",
                        source_sheet=sheet.title,
                        request_type=self._as_text(detail_row[0] if len(detail_row) > 0 else None),
                        system_type=current_system_type,
                        locality=current_locality,
                        department=current_department,
                        request_date=self._parse_date(row[1] if len(row) > 1 else None),
                        closed_date=self._parse_date(row[2] if len(row) > 2 else None),
                        due_date=self._parse_date(row[10] if len(row) > 10 else None),
                        ownership=self._as_text(row[3] if len(row) > 3 else None),
                        pipeline_year=self._as_text(row[4] if len(row) > 4 else None),
                        address=self._as_text(row[5] if len(row) > 5 else None),
                        manifestation=self._as_text(row[6] if len(row) > 6 else None),
                        repair_group=self._as_text(row[7] if len(row) > 7 else None),
                        damage_type=self._as_text(row[11] if len(row) > 11 else None),
                        applicant=self._as_text(row[12] if len(row) > 12 else None),
                        responsibility_zone=self._as_text(detail_row[1] if len(detail_row) > 1 else None),
                        consequences=self._as_text(detail_row[6] if len(detail_row) > 6 else None),
                        diameter=self._as_text(detail_row[7] if len(detail_row) > 7 else None),
                        material=self._as_text(detail_row[8] if len(detail_row) > 8 else None),
                        inventory_number=self._as_text(detail_row[9] if len(detail_row) > 9 else None),
                        journal_number=self._as_text(detail_row[10] if len(detail_row) > 10 else None),
                        note=self._as_text(detail_row[12] if len(detail_row) > 12 else None),
                    )
                )

            row_index += 1

        return parsed_requests

    def _parse_regime_sheet(self, sheet: Any) -> list[ParsedRequest]:
        rows = list(sheet.iter_rows(values_only=True))
        current_locality: str | None = None
        parsed_requests: list[ParsedRequest] = []

        for row in rows:
            if not row:
                continue

            first_value = row[0]
            if self._is_request_number(first_value):
                parsed_requests.append(
                    ParsedRequest(
                        request_number=int(first_value),
                        source_kind="regime_object",
                        source_sheet=sheet.title,
                        locality=current_locality,
                        request_date=self._parse_date(row[1] if len(row) > 1 else None),
                        department=self._as_text(row[2] if len(row) > 2 else None),
                        regime_object=self._as_text(row[3] if len(row) > 3 else None),
                        equipment_type=self._as_text(row[4] if len(row) > 4 else None),
                        equipment_number=self._as_text(row[5] if len(row) > 5 else None),
                        damage_type=self._as_text(row[6] if len(row) > 6 else None),
                        work_type=self._as_text(row[7] if len(row) > 7 else None),
                        damage_reason=self._as_text(row[8] if len(row) > 8 else None),
                        due_date=self._parse_date(row[9] if len(row) > 9 else None),
                        note=self._as_text(row[10] if len(row) > 10 else None),
                    )
                )
                continue

            first_text = self._as_text(first_value)
            if first_text and self._looks_like_locality_row(row):
                current_locality = first_text

        return parsed_requests

    @staticmethod
    def _is_request_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @classmethod
    def _is_network_detail_row(cls, row: tuple[Any, ...]) -> bool:
        if not row:
            return False
        first_value = row[0]
        if cls._is_request_number(first_value):
            return False
        return cls._normalize_text(first_value) not in cls._NETWORK_SKIP_LABELS

    @staticmethod
    def _looks_like_locality_row(row: tuple[Any, ...]) -> bool:
        first_text = ExcelRequestParser._as_text(row[0] if row else None)
        if not first_text:
            return False
        if not (first_text.startswith("Г.") or first_text.startswith("П.") or first_text.startswith("С.")):
            return False
        return all(value is None for value in row[1:12])

    @staticmethod
    def _as_text(value: Any) -> str | None:
        return clean_excel_text(value)

    @staticmethod
    def _normalize_text(value: Any) -> str:
        text = ExcelRequestParser._as_text(value)
        if text is None:
            return ""
        return text.lower().replace("ё", "е")

    @staticmethod
    def _parse_date(value: Any) -> date | None:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        text = ExcelRequestParser._as_text(value)
        if text is None:
            return None
        try:
            return datetime.strptime(text, "%d.%m.%Y").date()
        except ValueError:
            return None
