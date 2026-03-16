from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from app.config import Settings
from app.services.messages import MessageService

logger = logging.getLogger(__name__)

_DB_ERROR_MESSAGE = (
    "База данных временно недоступна или у пользователя нет нужных прав. "
    "Проверьте подключение к Postgres, статус сервера и права на service_request."
)


class TelegramBotRunner:
    def __init__(self, settings: Settings, message_service: MessageService) -> None:
        self._message_service = message_service
        self._application = Application.builder().token(settings.bot_token).build()
        self._application.add_handler(MessageHandler(filters.TEXT, self._handle_message))

    async def start(self) -> None:
        await self._application.initialize()
        await self._application.start()
        if self._application.updater is not None:
            await self._application.updater.start_polling()

    async def stop(self) -> None:
        if self._application.updater is not None:
            await self._application.updater.stop()
        await self._application.stop()
        await self._application.shutdown()

    async def _handle_message(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
    ) -> None:
        if update.message is None or update.message.text is None or update.effective_chat is None:
            return

        chat_id = update.effective_chat.id
        try:
            messages = self._message_service.build_messages(update.message.text, chat_id)
        except Exception:
            logger.exception("Failed to build Telegram response.")
            try:
                await context.bot.send_message(chat_id=chat_id, text=_DB_ERROR_MESSAGE)
            except Exception:
                logger.exception("Failed to send Telegram error response.")
            return

        for message in messages:
            try:
                await context.bot.send_message(chat_id=chat_id, text=message)
            except Exception:
                logger.exception("Failed to send Telegram response.")
