from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.config import Settings
from app.db import create_session_factory, init_database
from app.services import (
    ExcelRequestParser,
    IdMembersService,
    KeepAliveService,
    MailService,
    MessageService,
    RequestService,
    TelegramBotRunner,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


async def run_periodic(
    operation_name: str,
    operation: Callable[[], Awaitable[None]],
    interval_seconds: int,
    stop_event: asyncio.Event,
) -> None:
    while not stop_event.is_set():
        try:
            await operation()
        except Exception:
            logging.getLogger(__name__).exception("Periodic task %s failed.", operation_name)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            continue


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings.from_env()
    engine, session_factory = create_session_factory(settings.database_url)
    init_database(engine)

    id_members_service = IdMembersService(session_factory)
    request_service = RequestService(session_factory)
    message_service = MessageService(
        settings=settings,
        id_members_service=id_members_service,
        request_service=request_service,
    )
    telegram_bot = TelegramBotRunner(settings, message_service)
    mail_service = MailService(settings, ExcelRequestParser(), request_service)
    keep_alive_service = KeepAliveService(settings.keep_alive_url)

    stop_event = asyncio.Event()
    periodic_tasks = [
        asyncio.create_task(
            run_periodic(
                "mail-poller",
                mail_service.poll_inbox,
                settings.mail_interval_seconds,
                stop_event,
            )
        )
    ]
    if keep_alive_service.enabled:
        periodic_tasks.append(
            asyncio.create_task(
                run_periodic(
                    "keep-alive",
                    keep_alive_service.ping,
                    settings.keep_alive_interval_seconds,
                    stop_event,
                )
            )
        )

    await telegram_bot.start()

    app.state.settings = settings
    app.state.engine = engine
    app.state.telegram_bot = telegram_bot
    app.state.periodic_tasks = periodic_tasks
    app.state.stop_event = stop_event

    try:
        yield
    finally:
        stop_event.set()
        await telegram_bot.stop()
        await asyncio.gather(*periodic_tasks, return_exceptions=True)
        engine.dispose()


app = FastAPI(title="novogor-app", lifespan=lifespan)


@app.get("/")
async def root() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    settings = Settings.from_env()
    uvicorn.run(app, host=settings.app_host, port=settings.app_port)
