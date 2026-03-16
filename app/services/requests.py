from __future__ import annotations

import re
from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ServiceRequest
from app.db.session import session_scope
from app.schemas import ParsedRequest
from app.text_utils import clean_excel_text

_TOKEN_RE = re.compile(r"[^0-9a-zа-яё]+", re.IGNORECASE)
_LETTER_DIGIT_BOUNDARY_RE = re.compile(
    r"(?<=[a-zа-яё])(?=\d)|(?<=\d)(?=[a-zа-яё])",
    re.IGNORECASE,
)
_TOKEN_ALIASES = {
    "ц": "цех",
}


def normalize_search_text(*parts: str | None) -> str:
    cleaned_parts = [clean_excel_text(part) for part in parts]
    raw = " ".join(part for part in cleaned_parts if part)
    lowered = raw.lower().replace("ё", "е").replace("№", " ")
    separated = _LETTER_DIGIT_BOUNDARY_RE.sub(" ", lowered)
    tokens = [_TOKEN_ALIASES.get(token, token) for token in _TOKEN_RE.split(separated) if token]
    return f" {' '.join(tokens)} " if tokens else ""


class RequestService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def sync(self, parsed_requests: Sequence[ParsedRequest]) -> None:
        items_by_number = {item.request_number: item for item in parsed_requests}
        if not items_by_number:
            return

        request_numbers = sorted(items_by_number)
        with session_scope(self._session_factory) as session:
            existing_items = {
                item.request_number: item
                for item in session.scalars(
                    select(ServiceRequest).where(ServiceRequest.request_number.in_(request_numbers))
                ).all()
            }

            for request_number, parsed in items_by_number.items():
                entity = existing_items.get(request_number)
                if entity is None:
                    entity = ServiceRequest(
                        request_number=request_number,
                        source_kind=parsed.source_kind,
                        source_sheet=parsed.source_sheet,
                    )
                    session.add(entity)
                self._apply(entity, parsed)

            session.execute(
                delete(ServiceRequest).where(~ServiceRequest.request_number.in_(request_numbers))
            )

    def get_requests_by_type(self, request_type: str) -> list[ServiceRequest]:
        with session_scope(self._session_factory) as session:
            statement = (
                select(ServiceRequest)
                .where(ServiceRequest.request_type == request_type)
                .order_by(ServiceRequest.request_date.desc(), ServiceRequest.request_number.desc())
            )
            return list(session.scalars(statement).all())

    def get_requests_by_source_kind(self, source_kind: str) -> list[ServiceRequest]:
        with session_scope(self._session_factory) as session:
            statement = (
                select(ServiceRequest)
                .where(ServiceRequest.source_kind == source_kind)
                .order_by(ServiceRequest.request_date.desc(), ServiceRequest.request_number.desc())
            )
            return list(session.scalars(statement).all())

    def search(
        self,
        query: str,
        *,
        request_type: str | None = None,
        source_kind: str | None = None,
    ) -> list[ServiceRequest]:
        normalized_query = normalize_search_text(query)
        if not normalized_query:
            return []

        tokens = normalized_query.split()
        with session_scope(self._session_factory) as session:
            statement = select(ServiceRequest)
            if request_type is not None:
                statement = statement.where(ServiceRequest.request_type == request_type)
            if source_kind is not None:
                statement = statement.where(ServiceRequest.source_kind == source_kind)
            statement = statement.order_by(
                ServiceRequest.request_date.desc(),
                ServiceRequest.request_number.desc(),
            )

            if len(tokens) == 1 and tokens[0].isdigit():
                exact_statement = statement.where(ServiceRequest.request_number == int(tokens[0]))
                exact_matches = list(session.scalars(exact_statement).all())
                if exact_matches:
                    return exact_matches

            candidates = list(session.scalars(statement).all())
            return [item for item in candidates if self._matches(item, tokens)]

    @classmethod
    def _matches(cls, request: ServiceRequest, tokens: list[str]) -> bool:
        normalized_tokens = [f" {token} " for token in tokens]
        for field_text in cls._searchable_fields(request):
            if all(token in field_text for token in normalized_tokens):
                return True
        return False

    @staticmethod
    def _searchable_fields(request: ServiceRequest) -> list[str]:
        return [
            text
            for text in [
                normalize_search_text(request.request_type),
                normalize_search_text(request.system_type),
                normalize_search_text(request.locality),
                normalize_search_text(request.department),
                normalize_search_text(request.responsibility_zone),
                normalize_search_text(request.ownership),
                normalize_search_text(request.address),
                normalize_search_text(request.manifestation),
                normalize_search_text(request.consequences),
                normalize_search_text(request.repair_group),
                normalize_search_text(request.diameter),
                normalize_search_text(request.material),
                normalize_search_text(request.inventory_number),
                normalize_search_text(request.journal_number),
                normalize_search_text(request.damage_type),
                normalize_search_text(request.applicant),
                normalize_search_text(request.note),
                normalize_search_text(request.regime_object),
                normalize_search_text(request.equipment_type),
                normalize_search_text(request.equipment_number),
                normalize_search_text(request.work_type),
                normalize_search_text(request.damage_reason),
            ]
            if text
        ]

    @staticmethod
    def _apply(entity: ServiceRequest, parsed: ParsedRequest) -> None:
        entity.source_kind = parsed.source_kind
        entity.source_sheet = parsed.source_sheet
        entity.request_type = parsed.request_type
        entity.system_type = parsed.system_type
        entity.locality = parsed.locality
        entity.department = parsed.department
        entity.responsibility_zone = parsed.responsibility_zone
        entity.request_date = parsed.request_date
        entity.closed_date = parsed.closed_date
        entity.due_date = parsed.due_date
        entity.ownership = parsed.ownership
        entity.pipeline_year = parsed.pipeline_year
        entity.address = parsed.address
        entity.manifestation = parsed.manifestation
        entity.consequences = parsed.consequences
        entity.repair_group = parsed.repair_group
        entity.diameter = parsed.diameter
        entity.material = parsed.material
        entity.inventory_number = parsed.inventory_number
        entity.journal_number = parsed.journal_number
        entity.damage_type = parsed.damage_type
        entity.applicant = parsed.applicant
        entity.note = parsed.note
        entity.regime_object = parsed.regime_object
        entity.equipment_type = parsed.equipment_type
        entity.equipment_number = parsed.equipment_number
        entity.work_type = parsed.work_type
        entity.damage_reason = parsed.damage_reason
        entity.search_text = normalize_search_text(
            str(parsed.request_number),
            parsed.request_type,
            parsed.system_type,
            parsed.locality,
            parsed.department,
            parsed.responsibility_zone,
            parsed.ownership,
            parsed.address,
            parsed.manifestation,
            parsed.consequences,
            parsed.repair_group,
            parsed.damage_type,
            parsed.applicant,
            parsed.note,
            parsed.regime_object,
            parsed.equipment_type,
            parsed.equipment_number,
            parsed.work_type,
            parsed.damage_reason,
        )
