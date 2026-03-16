from __future__ import annotations

import asyncio
import logging
from urllib.error import URLError
from urllib.request import urlopen

logger = logging.getLogger(__name__)


class KeepAliveService:
    def __init__(self, url: str | None) -> None:
        self._url = self._normalize_url(url)

    @property
    def enabled(self) -> bool:
        return self._url is not None

    async def ping(self) -> None:
        if not self._url:
            return
        await asyncio.to_thread(self._ping_sync)

    def _ping_sync(self) -> None:
        try:
            with urlopen(self._url, timeout=10):
                return
        except URLError:
            logger.debug("Keep-alive request failed.", exc_info=True)
        except Exception:
            logger.exception("Unexpected keep-alive error.")

    @staticmethod
    def _normalize_url(url: str | None) -> str | None:
        if not url:
            return None
        normalized = url.strip()
        if not normalized.startswith(("http://", "https://")):
            normalized = f"http://{normalized}"
        return normalized if normalized.endswith("/") else f"{normalized}/"
