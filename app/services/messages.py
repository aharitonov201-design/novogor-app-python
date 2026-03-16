from __future__ import annotations

from datetime import date

from app.config import Settings
from app.db.models import ServiceRequest
from app.services.access import IdMembersService
from app.services.requests import RequestService
from app.text_utils import clean_excel_text


class MessageService:
    def __init__(
        self,
        settings: Settings,
        id_members_service: IdMembersService,
        request_service: RequestService,
    ) -> None:
        self._settings = settings
        self._id_members_service = id_members_service
        self._request_service = request_service

    def build_messages(self, text: str, chat_id: int) -> list[str]:
        if self._id_members_service.is_present(chat_id):
            result = self.get_response_text(text)
        else:
            result = self.check_new_user(text, chat_id)
        return self._split_message(result)

    def get_response_text(self, message_text: str) -> str:
        normalized = message_text.lower().strip()
        if not normalized or normalized in {"/start", "/help", "help", "помощь"}:
            return self._help_text()

        typed_query = self._parse_type_query(message_text)
        if typed_query is not None:
            request_type, empty_label, query = typed_query
            if query:
                return self._format_filtered_type_list(request_type, empty_label, query)
            return self._format_type_list(request_type, empty_label)

        source_query = self._parse_source_query(message_text)
        if source_query is not None:
            source_kind, title, empty_label, query = source_query
            if query:
                return self._format_filtered_source_list(source_kind, title, empty_label, query)
            return self._format_source_list(source_kind, title, empty_label)

        matches = self._request_service.search(message_text)
        if not matches:
            return f'ничего не найдено по запросу "{message_text.strip()}"'
        if len(matches) == 1:
            return self._format_request_details(matches[0])
        formatted = "\n\n".join(
            self._format_request_details(item, prefix=self._emoji_number(index))
            for index, item in enumerate(matches, start=1)
        )
        return f"Найдено {len(matches)} заявок:\n\n{formatted}"

    def check_new_user(self, text: str, chat_id: int) -> str:
        if text == self._settings.bot_password:
            self._id_members_service.save(chat_id)
            return "пароль подтверждён"
        return "введите пароль"

    def _format_type_list(self, request_type: str, empty_label: str) -> str:
        requests = self._request_service.get_requests_by_type(request_type)
        if not requests:
            return f"нет {empty_label} заявок"

        lines = [f"{self._type_title(request_type)} ({len(requests)}):"]
        lines.extend(
            f"{self._emoji_number(index)} {self._format_request_summary(item)}"
            for index, item in enumerate(requests, start=1)
        )
        return "\n".join(lines)

    def _format_filtered_type_list(self, request_type: str, empty_label: str, query: str) -> str:
        requests = self._request_service.search(query, request_type=request_type)
        if not requests:
            return f'нет {empty_label} заявок по запросу "{query}"'

        lines = [f'{self._type_title(request_type)} по запросу "{query}" ({len(requests)}):']
        lines.extend(
            f"{self._emoji_number(index)} {self._format_request_summary(item)}"
            for index, item in enumerate(requests, start=1)
        )
        return "\n".join(lines)

    def _format_source_list(self, source_kind: str, title: str, empty_label: str) -> str:
        requests = self._request_service.get_requests_by_source_kind(source_kind)
        if not requests:
            return f"нет {empty_label}"

        lines = [f"{title} ({len(requests)}):"]
        lines.extend(
            f"{self._emoji_number(index)} {self._format_request_summary(item)}"
            for index, item in enumerate(requests, start=1)
        )
        return "\n".join(lines)

    def _format_filtered_source_list(
        self,
        source_kind: str,
        title: str,
        empty_label: str,
        query: str,
    ) -> str:
        requests = self._request_service.search(query, source_kind=source_kind)
        if not requests:
            return f'нет {empty_label} по запросу "{query}"'

        lines = [f'{title} по запросу "{query}" ({len(requests)}):']
        lines.extend(
            f"{self._emoji_number(index)} {self._format_request_summary(item)}"
            for index, item in enumerate(requests, start=1)
        )
        return "\n".join(lines)

    def _format_request_summary(self, request: ServiceRequest) -> str:
        parts = [str(request.request_number)]
        if request.request_date is not None:
            parts.append(self._format_date(request.request_date))
        parts.append(self._display_text(request.display_location) or request.display_location)
        parts.append(
            self._display_text(request.manifestation)
            or self._display_text(request.damage_type)
            or self._display_text(request.work_type)
            or "без описания"
        )
        if request.due_date is not None:
            parts.append(f"до {self._format_date(request.due_date)}")
        return " | ".join(parts)

    def _format_request_details(self, request: ServiceRequest, prefix: str | None = None) -> str:
        title = f"Заявка {request.request_number}"
        if prefix:
            title = f"{prefix} {title}"
        lines = [title]
        fields: list[tuple[str, str | None]] = [
            ("Раздел", self._display_source_kind(request.source_kind)),
            ("Тип заявки", self._display_text(request.request_type)),
            ("Тип системы", self._display_text(request.system_type)),
            ("Дата заявки", self._format_date(request.request_date)),
            ("Дата закрытия", self._format_date(request.closed_date)),
            ("Срок устранения", self._format_date(request.due_date)),
            ("Нас. пункт", self._display_text(request.locality)),
            ("Подразделение", self._display_text(request.department)),
            ("Зона ответственности", self._display_text(request.responsibility_zone)),
            ("Принадлежность объекта", self._display_text(request.ownership)),
            ("Год приемки трубопровода", self._display_text(request.pipeline_year)),
            ("Адрес", self._display_text(request.address)),
            ("Режимный объект", self._display_text(request.regime_object)),
            ("Вид оборудования", self._display_text(request.equipment_type)),
            ("Номер", self._display_text(request.equipment_number)),
            ("Проявление", self._display_text(request.manifestation)),
            ("Последствия", self._display_text(request.consequences)),
            ("Группа ремонта", self._display_text(request.repair_group)),
            ("Диаметр", self._display_text(request.diameter)),
            ("Материал", self._display_text(request.material)),
            ("Инвентарный №", self._display_text(request.inventory_number)),
            ("№ журнала", self._display_text(request.journal_number)),
            ("Вид повреждения", self._display_text(request.damage_type)),
            ("Вид работ", self._display_text(request.work_type)),
            ("Причина повреждения", self._display_text(request.damage_reason)),
            ("Заявитель", self._display_text(request.applicant)),
            ("Примечание", self._display_text(request.note)),
        ]
        for label, value in fields:
            if value:
                lines.extend(self._format_labeled_value(label, value))
        return "\n".join(lines)

    def _help_text(self) -> str:
        return (
            "Я могу показать заявки по типу, номеру, адресу или режимному объекту.\n\n"
            "Примеры запросов:\n"
            "• аварийные\n"
            "• плановые\n"
            "• режимные\n"
            "• режимные объекты\n"
            "• режимные речник\n"
            "• аварийные максима 5\n"
            "• плановые академика\n"
            "• 548535\n"
            "• максима 5\n"
            "• академика\n"
            "• цех 6\n"
            "• цех №6\n\n"
            "Можно искать и по названию режимного объекта или подразделения."
        )

    def _split_message(self, text: str) -> list[str]:
        limit = self._settings.telegram_message_limit
        if len(text) <= limit:
            return [text]

        messages: list[str] = []
        current = ""
        for line in text.splitlines(keepends=True):
            if current and len(current) + len(line) > limit:
                messages.append(current.rstrip())
                current = line
            else:
                current += line

        if current:
            messages.append(current.rstrip())
        return messages

    @staticmethod
    def _display_source_kind(source_kind: str) -> str:
        if source_kind == "network":
            return "Сети"
        if source_kind == "regime_object":
            return "Режимные объекты"
        return source_kind

    @staticmethod
    def _display_text(value: str | None) -> str | None:
        return clean_excel_text(value)

    @staticmethod
    def _format_labeled_value(label: str, value: str) -> list[str]:
        value_lines = value.splitlines() or [value]
        lines = [f"{label}: {value_lines[0]}"]
        lines.extend(f"  {line}" for line in value_lines[1:] if line)
        return lines

    @staticmethod
    def _type_title(request_type: str) -> str:
        if request_type == "Аварийная":
            return "Аварийные заявки"
        if request_type == "Плановая":
            return "Плановые заявки"
        return f"{request_type} заявки"

    @staticmethod
    def _parse_type_query(message_text: str) -> tuple[str, str, str] | None:
        normalized = message_text.strip()
        if not normalized:
            return None
        parts = normalized.split(maxsplit=1)
        command = parts[0].lower()
        query = parts[1].strip() if len(parts) > 1 else ""
        if command.startswith("авар"):
            return ("Аварийная", "аварийных", query)
        if command.startswith("план"):
            return ("Плановая", "плановых", query)
        return None

    @staticmethod
    def _parse_source_query(message_text: str) -> tuple[str, str, str, str] | None:
        parts = message_text.strip().split()
        if not parts:
            return None
        if not parts[0].lower().startswith("режим"):
            return None

        remainder = parts[1:]
        if remainder and remainder[0].lower().startswith("объект"):
            remainder = remainder[1:]

        query = " ".join(remainder).strip()
        return ("regime_object", "Режимные объекты", "режимных объектов", query)

    @staticmethod
    def _emoji_number(value: int) -> str:
        digits = {
            "0": "0️⃣",
            "1": "1️⃣",
            "2": "2️⃣",
            "3": "3️⃣",
            "4": "4️⃣",
            "5": "5️⃣",
            "6": "6️⃣",
            "7": "7️⃣",
            "8": "8️⃣",
            "9": "9️⃣",
        }
        return "".join(digits[digit] for digit in str(value))

    @staticmethod
    def _format_date(value: date | None) -> str | None:
        if value is None:
            return None
        return value.strftime("%d.%m.%Y")
