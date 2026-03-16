from __future__ import annotations

from datetime import date
from io import BytesIO
from unittest import TestCase

from email.message import EmailMessage
from openpyxl import Workbook

from app.services.excel_parser import ExcelRequestParser


class ExcelRequestParserTests(TestCase):
    def test_parses_network_and_regime_requests(self) -> None:
        workbook = Workbook()
        network_sheet = workbook.active
        network_sheet.title = "Отчет по сетям"
        network_sheet.append(["Полный отчет по заявкам за период (сети+станции)"])
        network_sheet.append(["c 01.03.2026 по 31.03.2026"])
        network_sheet.append([])
        network_sheet.append(["Тип заявки: Аварийная; Плановая"])
        network_sheet.append(["Подразделение: Все подразделения, с учетом подотделов"])
        network_sheet.append([])
        network_sheet.append([])
        network_sheet.append([])
        network_sheet.append([
            "№ заявки",
            "Дата заявки",
            "Дата закрытия заявки",
            "Принадлеж-ность  объекта",
            "Год приемки трубопровода",
            "Адрес",
            "Проявление ",
            "Группа ремонта / подгруппа ремонта",
            None,
            None,
            "Срок устранения",
            "Виды повреждений",
            "Заявитель",
        ])
        network_sheet.append([
            "Тип заявки",
            "Зона ответственности",
            None,
            None,
            None,
            None,
            "Последствия",
            "  Диаметр",
            " Материал",
            "Инвентарный №",
            " № журнала",
            None,
            "Примечание",
        ])
        network_sheet.append(["Тип системы", "Водоотведение"])
        network_sheet.append(["Нас. пункт", "Г. ПЕРМЬ, БЕЗ РАЙОНА"])
        network_sheet.append(["Подразделение", "Цех 6 Канализация левого берега"])
        network_sheet.append([
            548535,
            date(2026, 3, 13),
            None,
            "Принадлежит Новогор-Прикамье",
            None,
            "Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к.",
            "Подпор",
            "Канализационная сеть/Канализация - дворовая сеть",
            None,
            None,
            date(2026, 3, 14),
            "Труба - засорение",
            "Чудинов Василий Владимирович",
        ])
        network_sheet.append([
            "Аварийная",
            "Ленинский, Мотовилихинский участок цех №6",
            None,
            None,
            None,
            None,
            "Подтопление подвалов зданий",
            150,
            "Керамика",
            "1264ж",
            None,
            None,
            "05.03.2026 Засорение пропустили_x000D_06.03.2026 повторное обращение_x000D_07.03.2026 повторное обращение - засорение устранили",
        ])

        regime_sheet = workbook.create_sheet("Отчет по режимным объектам")
        regime_sheet.append(["Оперативная обстановка ЦДС по режимным объектам"])
        regime_sheet.append(["c 01.03.2026 по 31.03.2026"])
        regime_sheet.append([])
        regime_sheet.append(["Тип заявки: Аварийная; Плановая"])
        regime_sheet.append(["Подразделение: Все подразделения, с учетом подотделов"])
        regime_sheet.append([])
        regime_sheet.append([])
        regime_sheet.append([
            "№ заявки",
            "Дата заявки",
            "Подразделение",
            "Режимный объект",
            "Вид оборудования",
            "Номер",
            "Вид повреждения",
            "Вид работ",
            "Причина повреждения",
            "Срок устранения",
            " Примечание",
        ])
        regime_sheet.append(["Г. ПЕРМЬ, ДЗЕРЖИНСКИЙ"])
        regime_sheet.append([
            261814,
            date(2026, 3, 2),
            "Дзержинская группа КНС Речник цех №2",
            "КНС Речник цех №2",
            None,
            "1н",
            "Засорение",
            "По механической части",
            "Причина не выявлена",
            date(2026, 3, 31),
            "Агр №1,2 - засорение",
        ])

        stream = BytesIO()
        workbook.save(stream)
        workbook.close()

        message = EmailMessage()
        message.add_attachment(
            stream.getvalue(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="requests.xlsx",
        )

        parser = ExcelRequestParser()
        parsed = parser.parse_attachment(next(message.iter_attachments()))

        self.assertEqual(len(parsed), 2)

        network_request = parsed[0]
        self.assertEqual(network_request.request_number, 548535)
        self.assertEqual(network_request.request_type, "Аварийная")
        self.assertEqual(network_request.system_type, "Водоотведение")
        self.assertEqual(network_request.locality, "Г. ПЕРМЬ, БЕЗ РАЙОНА")
        self.assertEqual(network_request.department, "Цех 6 Канализация левого берега")
        self.assertEqual(network_request.responsibility_zone, "Ленинский, Мотовилихинский участок цех №6")
        self.assertEqual(network_request.address, "Г. ПЕРМЬ, УЛ. МАКСИМА ГОРЬКОГО, д. 5, к.")
        self.assertEqual(network_request.manifestation, "Подпор")
        self.assertEqual(network_request.consequences, "Подтопление подвалов зданий")
        self.assertEqual(network_request.damage_type, "Труба - засорение")
        self.assertEqual(
            network_request.note,
            "05.03.2026 Засорение пропустили\n"
            "06.03.2026 повторное обращение\n"
            "07.03.2026 повторное обращение - засорение устранили",
        )
        self.assertEqual(network_request.request_date, date(2026, 3, 13))
        self.assertEqual(network_request.due_date, date(2026, 3, 14))

        regime_request = parsed[1]
        self.assertEqual(regime_request.request_number, 261814)
        self.assertIsNone(regime_request.request_type)
        self.assertEqual(regime_request.locality, "Г. ПЕРМЬ, ДЗЕРЖИНСКИЙ")
        self.assertEqual(regime_request.regime_object, "КНС Речник цех №2")
        self.assertEqual(regime_request.equipment_number, "1н")
        self.assertEqual(regime_request.damage_type, "Засорение")
        self.assertEqual(regime_request.work_type, "По механической части")
        self.assertEqual(regime_request.damage_reason, "Причина не выявлена")
        self.assertEqual(regime_request.note, "Агр №1,2 - засорение")
