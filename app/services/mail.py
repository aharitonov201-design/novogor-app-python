from __future__ import annotations

import asyncio
import email
import imaplib
import logging
import ssl
from contextlib import suppress
from email.header import decode_header, make_header
from email.message import Message
from email.policy import default
from typing import Any

from app.config import Settings
from app.services.excel_parser import ExcelRequestParser
from app.services.requests import RequestService

logger = logging.getLogger(__name__)


class MailService:
    def __init__(
        self,
        settings: Settings,
        parser: ExcelRequestParser,
        request_service: RequestService,
    ) -> None:
        self._settings = settings
        self._parser = parser
        self._request_service = request_service

    async def poll_inbox(self) -> None:
        await asyncio.to_thread(self._poll_inbox_sync)

    def _poll_inbox_sync(self) -> None:
        client = imaplib.IMAP4_SSL(self._settings.mail_host, ssl_context=self._ssl_context())
        try:
            client.login(self._settings.mail_login, self._settings.mail_password)
            status, _ = client.select(self._settings.imap_folder)
            if status != "OK":
                logger.warning("Failed to open IMAP folder %s.", self._settings.imap_folder)
                return

            status, data = client.search(None, "UNSEEN")
            if status != "OK" or not data or not data[0]:
                return

            for uid in data[0].split():
                status, payload = client.fetch(uid, "(RFC822)")
                if status != "OK":
                    continue
                raw_message = self._extract_rfc822(payload)
                if raw_message is None:
                    continue

                message = email.message_from_bytes(raw_message, policy=default)
                self._process_message(message)
                client.store(uid, "+FLAGS", r"(\Seen)")
        finally:
            with suppress(Exception):
                client.close()
            with suppress(Exception):
                client.logout()

    def _process_message(self, message: Message) -> None:
        parsed_requests = []
        for part in message.walk():
            parsed_requests.extend(self._parser.parse_attachment(part))
        if parsed_requests:
            self._request_service.sync(parsed_requests)
            logger.info(
                "Imported %s requests from email %s.",
                len(parsed_requests),
                self._decode_header_value(message.get("Subject")),
            )

    @staticmethod
    def _extract_rfc822(payload: list[Any]) -> bytes | None:
        for item in payload:
            if isinstance(item, tuple) and len(item) > 1:
                return item[1]
        return None

    @staticmethod
    def _decode_header_value(value: str | None) -> str:
        if not value:
            return ""
        return str(make_header(decode_header(value)))

    @staticmethod
    def _ssl_context() -> ssl.SSLContext:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        if hasattr(ssl, "TLSVersion"):
            context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context
