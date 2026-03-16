from __future__ import annotations

from datetime import date
from unittest import TestCase

from app.db import create_session_factory, init_database
from app.schemas import ParsedRequest
from app.services.requests import RequestService


class RequestServiceTests(TestCase):
    def setUp(self) -> None:
        self.engine, self.session_factory = create_session_factory("sqlite://")
        init_database(self.engine)
        self.service = RequestService(self.session_factory)

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_sync_search_and_filter_requests(self) -> None:
        self.service.sync(
            [
                ParsedRequest(
                    request_number=548535,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Аварийная",
                    request_date=date(2026, 3, 13),
                    due_date=date(2026, 3, 14),
                    address="Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к.",
                    manifestation="Подпор",
                    locality="Г. ПЕРМЬ, БЕЗ РАЙОНА",
                    department="Цех 6 Канализация левого берега",
                ),
                ParsedRequest(
                    request_number=548600,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Плановая",
                    request_date=date(2026, 3, 12),
                    due_date=date(2026, 3, 20),
                    address="Г. ПЕРМЬ, УЛ. АКАДЕМИКА КОРОЛЕВА, д. 7",
                    manifestation="Обследование сети",
                    locality="Г. ПЕРМЬ, ИНДУСТРИАЛЬНЫЙ",
                    department="Цех 12 Водоснабжение",
                ),
                ParsedRequest(
                    request_number=548601,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Плановая",
                    request_date=date(2026, 3, 11),
                    due_date=date(2026, 3, 21),
                    address="Г. ПЕРМЬ, УЛ. АКАДЕМИКА ВЕДЕНЕЕВА, д. 10",
                    manifestation="Проверка подключения",
                    locality="Г. ПЕРМЬ, МОТОВИЛИХИНСКИЙ",
                    department="Цех 4 Канализация",
                ),
                ParsedRequest(
                    request_number=261814,
                    source_kind="regime_object",
                    source_sheet="Отчет по режимным объектам",
                    request_date=date(2026, 3, 2),
                    due_date=date(2026, 3, 31),
                    locality="Г. ПЕРМЬ, ДЗЕРЖИНСКИЙ",
                    department="Дзержинская группа КНС Речник цех №2",
                    regime_object="КНС Речник цех №2",
                    equipment_number="1н",
                    damage_type="Засорение",
                    work_type="По механической части",
                ),
            ]
        )

        accidents = self.service.get_requests_by_type("Аварийная")
        self.assertEqual([item.request_number for item in accidents], [548535])

        regime_objects = self.service.get_requests_by_source_kind("regime_object")
        self.assertEqual([item.request_number for item in regime_objects], [261814])

        single_match = self.service.search("максима 5")
        self.assertEqual([item.request_number for item in single_match], [548535])

        multi_match = self.service.search("академика")
        self.assertEqual([item.request_number for item in multi_match], [548600, 548601])

        workshop_match = self.service.search("цех 6")
        self.assertEqual([item.request_number for item in workshop_match], [548535])

        compact_workshop_match = self.service.search("цех6")
        self.assertEqual([item.request_number for item in compact_workshop_match], [548535])

        symbol_workshop_match = self.service.search("цех №6")
        self.assertEqual([item.request_number for item in symbol_workshop_match], [548535])

        short_workshop_match = self.service.search("ц 6")
        self.assertEqual([item.request_number for item in short_workshop_match], [548535])

        planned_matches = self.service.search("академика", request_type="Плановая")
        self.assertEqual([item.request_number for item in planned_matches], [548600, 548601])

        accident_matches = self.service.search("академика", request_type="Аварийная")
        self.assertEqual(accident_matches, [])

        regime_matches = self.service.search("речник", source_kind="regime_object")
        self.assertEqual([item.request_number for item in regime_matches], [261814])

        exact_planned = self.service.search("548535", request_type="Плановая")
        self.assertEqual(exact_planned, [])

    def test_sync_replaces_missing_requests(self) -> None:
        self.service.sync(
            [
                ParsedRequest(
                    request_number=1,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Аварийная",
                ),
                ParsedRequest(
                    request_number=2,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Плановая",
                ),
            ]
        )
        self.service.sync(
            [
                ParsedRequest(
                    request_number=2,
                    source_kind="network",
                    source_sheet="Отчет по сетям",
                    request_type="Плановая",
                )
            ]
        )

        self.assertEqual([item.request_number for item in self.service.search("2")], [2])
        self.assertEqual(self.service.search("1"), [])
