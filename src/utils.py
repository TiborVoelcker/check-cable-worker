import json
from http import HTTPMethod
from typing import Any, overload

import js
from pyodide.ffi import to_js
from workers import Response, fetch


def dict_to_js(d: dict) -> js.Object:
    return to_js(d, dict_converter=js.Object.fromEntries)


def log(*args) -> None:
    js.console.log(*args)


def debug(*args) -> None:
    js.console.debug(*args)


def info(*args) -> None:
    js.console.info(*args)


def error(*args) -> None:
    js.console.error(*args)


class FetchError(Exception):
    def __init__(
        self,
        message: str,
        *,
        path: str,
        status: int | None = None,
    ) -> None:
        self.status = status
        self.path = path

        message = f"Error requesting '/{path}': " + message
        super().__init__(message)


@overload
async def post(
    url: str,
    payload: str,
    headers: dict[str, str] | None = None,
    *,
    return_json: bool = False,
) -> Response: ...


@overload
async def post(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    *,
    return_json: bool = False,
) -> dict[str, Any]: ...


async def post(
    url: str,
    payload: str | dict[str, Any],
    headers: dict[str, str] | None = None,
    *,
    return_json: bool = False,
) -> Response | dict[str, Any]:
    if isinstance(payload, dict):
        payload = json.dumps(payload, ensure_ascii=True)

    debug(f"Requesting '{url}' with payload:", payload)
    resp = await fetch(
        url,
        method=HTTPMethod.POST,
        headers=headers,
        body=payload,
    )
    text = await resp.clone().text()
    debug(f"Got response {resp.status} ({resp.status_text}):\n", text[:300])

    if not resp.ok:
        await _handle_api_error(resp, url)

    if return_json:
        return await _get_json_or_raise(resp, url)

    return resp


async def _handle_api_error(resp: Response, path: str) -> None:
    text = await resp.text()
    msg = f"HTTP {resp.status}\n{text[:300]}"
    raise FetchError(msg, path=path, status=resp.status)


async def _get_json_or_raise(resp: Response, path: str) -> Any:
    try:
        json_data = await resp.json()
    except Exception as e:
        text = await resp.text()
        raise FetchError(f"Invalid JSON\n{text[:300]}", path=path) from e

    debug("Got JSON:", json_data)
    return json_data
