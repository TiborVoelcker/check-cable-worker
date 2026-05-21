from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from utils import info, post

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Iterable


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

        await post(self._url, message, headers)

    async def publish_error(self, error: Exception) -> None:
        info("Publishing error to NTFY: %s", error)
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
        await client.publish_error(e)
        raise
