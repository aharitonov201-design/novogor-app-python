from __future__ import annotations

from datetime import date
from unittest import TestCase

from app.config import Settings
from app.db.models import ServiceRequest
from app.services.messages import MessageService


class _FakeIdMembersService:
    def __init__(self, present_ids: set[int] | None = None) -> None:
        self.present_ids = present_ids or set()
        self.saved_ids: list[int] = []

    def is_present(self, member_id: int) -> bool:
        return member_id in self.present_ids

    def save(self, member_id: int) -> None:
        self.saved_ids.append(member_id)
        self.present_ids.add(member_id)


class _FakeRequestService:
    def __init__(
        self,
        requests_by_type: dict[str, list[ServiceRequest]],
        requests_by_source_kind: dict[str, list[ServiceRequest]],
        searches: dict[tuple[str | None, str | None, str], list[ServiceRequest]],
    ) -> None:
        self._requests_by_type = requests_by_type
        self._requests_by_source_kind = requests_by_source_kind
        self._searches = searches

    def get_requests_by_type(self, request_type: str) -> list[ServiceRequest]:
        return self._requests_by_type.get(request_type, [])

    def get_requests_by_source_kind(self, source_kind: str) -> list[ServiceRequest]:
        return self._requests_by_source_kind.get(source_kind, [])

    def search(
        self,
        query: str,
        *,
        request_type: str | None = None,
        source_kind: str | None = None,
    ) -> list[ServiceRequest]:
        return self._searches.get((request_type, source_kind, query), [])


class MessageServiceTests(TestCase):
    def setUp(self) -> None:
        settings = Settings(
            database_url="sqlite://",
            bot_token="token",
            bot_username="bot",
            bot_password="secret",
            mail_host="mail.example.com",
            mail_login="user",
            mail_password="pass",
        )
        accident_request = ServiceRequest(
            request_number=548535,
            source_kind="network",
            source_sheet="Отчет по сетям",
            request_type="Аварийная",
            request_date=date(2026, 3, 13),
            due_date=date(2026, 3, 14),
            locality="Г. ПЕРМЬ, БЕЗ РАЙОНА",
            department="Цех 6 Канализация левого берега",
            responsibility_zone="Ленинский, Мотовилихинский участок цех №6",
            address="Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к.",
            manifestation="Подпор",
            consequences="Подтопление подвалов зданий",
            damage_type="Труба - засорение",
            applicant="Чудинов Василий Владимирович",
            note="05.03.2026 Засорение пропустили_x000D_06.03.2026 повторное обращение_x000D_07.03.2026 повторное обращение - засорение устранили",
            search_text="548535 г пермь ул максима горького д 5",
        )
        plan_request = ServiceRequest(
            request_number=548600,
            source_kind="network",
            source_sheet="Отчет по сетям",
            request_type="Плановая",
            request_date=date(2026, 3, 12),
            due_date=date(2026, 3, 20),
            address="Г. ПЕРМЬ, УЛ. АКАДЕМИКА КОРОЛЕВА, д. 7",
            manifestation="Обследование сети",
            search_text="548600 г пермь ул академика королева д 7",
        )
        second_plan_request = ServiceRequest(
            request_number=548601,
            source_kind="network",
            source_sheet="Отчет по сетям",
            request_type="Плановая",
            request_date=date(2026, 3, 11),
            due_date=date(2026, 3, 21),
            address="Г. ПЕРМЬ, УЛ. АКАДЕМИКА ВЕДЕНЕЕВА, д. 10",
            manifestation="Проверка подключения",
            search_text="548601 г пермь ул академика веденеева д 10",
        )
        regime_request = ServiceRequest(
            request_number=261814,
            source_kind="regime_object",
            source_sheet="Отчет по режимным объектам",
            request_date=date(2026, 3, 2),
            locality="Г. ПЕРМЬ, ДЗЕРЖИНСКИЙ",
            department="Дзержинская группа КНС Речник цех №2",
            regime_object="КНС Речник цех №2",
            equipment_number="1н",
            damage_type="Засорение",
            work_type="По механической части",
            due_date=date(2026, 3, 31),
            search_text="261814 кнс речник цех 2",
        )
        self.access = _FakeIdMembersService({1})
        self.service = MessageService(
            settings=settings,
            id_members_service=self.access,
            request_service=_FakeRequestService(
                requests_by_type={
                    "Аварийная": [accident_request],
                    "Плановая": [plan_request, second_plan_request],
                },
                requests_by_source_kind={
                    "regime_object": [regime_request],
                },
                searches={
                    (None, None, "максима 5"): [accident_request],
                    (None, None, "академика"): [plan_request, second_plan_request],
                    ("Аварийная", None, "максима 5"): [accident_request],
                    ("Плановая", None, "академика"): [plan_request, second_plan_request],
                    (None, "regime_object", "речник"): [regime_request],
                },
            ),
        )

    def test_requires_password_for_unknown_user(self) -> None:
        result = self.service.build_messages("wrong", 2)

        self.assertEqual(result, ["введите пароль"])

    def test_accepts_password_for_unknown_user(self) -> None:
        result = self.service.build_messages("secret", 2)

        self.assertEqual(result, ["пароль подтверждён"])
        self.assertEqual(self.access.saved_ids, [2])

    def test_returns_minimal_summary_for_type_list(self) -> None:
        result = self.service.build_messages("аварийные", 1)

        self.assertEqual(
            result,
            [
                "Аварийные заявки (1):\n"
                "1️⃣ 548535 | 13.03.2026 | Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к. | Подпор | до 14.03.2026"
            ],
        )

    def test_returns_filtered_summary_for_type_and_address(self) -> None:
        result = self.service.build_messages("плановые академика", 1)

        self.assertEqual(
            result,
            [
                "Плановые заявки по запросу \"академика\" (2):\n"
                "1️⃣ 548600 | 12.03.2026 | Г. ПЕРМЬ, УЛ. АКАДЕМИКА КОРОЛЕВА, д. 7 | Обследование сети | до 20.03.2026\n"
                "2️⃣ 548601 | 11.03.2026 | Г. ПЕРМЬ, УЛ. АКАДЕМИКА ВЕДЕНЕЕВА, д. 10 | Проверка подключения | до 21.03.2026"
            ],
        )

    def test_returns_regime_objects_list(self) -> None:
        result = self.service.build_messages("режимные", 1)

        self.assertEqual(
            result,
            [
                "Режимные объекты (1):\n"
                "1️⃣ 261814 | 02.03.2026 | КНС Речник цех №2 | Засорение | до 31.03.2026"
            ],
        )

    def test_returns_filtered_regime_objects_list(self) -> None:
        result = self.service.build_messages("режимные объекты речник", 1)

        self.assertEqual(
            result,
            [
                "Режимные объекты по запросу \"речник\" (1):\n"
                "1️⃣ 261814 | 02.03.2026 | КНС Речник цех №2 | Засорение | до 31.03.2026"
            ],
        )

    def test_returns_full_details_for_single_search(self) -> None:
        result = self.service.build_messages("максима 5", 1)

        self.assertEqual(
            result,
            [
                "Заявка 548535\n"
                "Раздел: Сети\n"
                "Тип заявки: Аварийная\n"
                "Дата заявки: 13.03.2026\n"
                "Срок устранения: 14.03.2026\n"
                "Нас. пункт: Г. ПЕРМЬ, БЕЗ РАЙОНА\n"
                "Подразделение: Цех 6 Канализация левого берега\n"
                "Зона ответственности: Ленинский, Мотовилихинский участок цех №6\n"
                "Адрес: Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к.\n"
                "Проявление: Подпор\n"
                "Последствия: Подтопление подвалов зданий\n"
                "Вид повреждения: Труба - засорение\n"
                "Заявитель: Чудинов Василий Владимирович\n"
                "Примечание: 05.03.2026 Засорение пропустили\n"
                "  06.03.2026 повторное обращение\n"
                "  07.03.2026 повторное обращение - засорение устранили"
            ],
        )

    def test_returns_numbered_details_for_multiple_search_results(self) -> None:
        result = self.service.build_messages("академика", 1)

        self.assertEqual(
            result,
            [
                "Найдено 2 заявок:\n\n"
                "1️⃣ Заявка 548600\n"
                "Раздел: Сети\n"
                "Тип заявки: Плановая\n"
                "Дата заявки: 12.03.2026\n"
                "Срок устранения: 20.03.2026\n"
                "Адрес: Г. ПЕРМЬ, УЛ. АКАДЕМИКА КОРОЛЕВА, д. 7\n"
                "Проявление: Обследование сети\n\n"
                "2️⃣ Заявка 548601\n"
                "Раздел: Сети\n"
                "Тип заявки: Плановая\n"
                "Дата заявки: 11.03.2026\n"
                "Срок устранения: 21.03.2026\n"
                "Адрес: Г. ПЕРМЬ, УЛ. АКАДЕМИКА ВЕДЕНЕЕВА, д. 10\n"
                "Проявление: Проверка подключения"
            ],
        )
