from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from http import HTTPMethod
from typing import TYPE_CHECKING

from workers import fetch

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Iterable

LOGGER = logging.getLogger(__name__)


class NtfyError(Exception):
    pass


class NtfyClient:
    def __init__(self, base_url: str, topic: str) -> None:
        base_url = base_url.rstrip("/")
        topic = topic.lstrip("/")
        self._url = f"{base_url}/{topic}"

    async def publish(
        self,
        *,
        title: str,
        message: str,
        tags: Iterable[str] | None = None,
        priority: int | None = None,
    ) -> None:
        headers = {
            "content-type": "text/plain; charset=utf-8",
            "x-title": title,
        }
        if tags:
            headers["x-tags"] = ",".join(tags)
        if priority is not None:
            headers["x-priority"] = str(priority)

        LOGGER.debug(
            "Publishing to NTFY: title=%r, tags=%r, priority=%r",
            title,
            tags,
            priority,
        )
        resp = await fetch(
            self._url,
            method=HTTPMethod.POST,
            headers=headers,
            body=message,
        )
        LOGGER.debug("NTFY publish response: HTTP %d", resp.status)
        if not resp.ok:
            body = await resp.text()
            raise NtfyError(f"NTFY publish failed (HTTP {resp.status}: {body[:300]})")

    async def publish_error(self, error: Exception) -> None:
        LOGGER.info("Publishing error to NTFY: %s", error)
        await self.publish(
            title="Error in check-cable-worker",
            message=str(error),
            tags=["error"],
            priority=2,
        )


@asynccontextmanager
async def ntfy_error_manager(base_url: str, topic: str) -> AsyncGenerator[NtfyClient]:
    client = NtfyClient(base_url, topic)

    try:
        yield client
    except Exception as e:
        LOGGER.exception("Error in ntfy_error_manager context")
        await client.publish_error(e)
