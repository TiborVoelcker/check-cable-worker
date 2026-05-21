from __future__ import annotations

import json
import logging
from http import HTTPMethod
from typing import TYPE_CHECKING, Any

from pydantic import TypeAdapter
from workers import Response, fetch

from app_state import FaultInfo

if TYPE_CHECKING:
    from config import VodafoneAddress

LOGGER = logging.getLogger(__name__)


class VodafoneApiError(Exception):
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


class VodafoneClient:
    _BASE = "https://eu3.api.vodafone.com/netassistant/v1"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

        self._headers = {
            "x-apikey": self._api_key,
            "content-type": "application/json",
            "accept": "application/json",
        }

    async def _post_json(self, path: str, payload: dict[str, Any]) -> Any:
        url = f"{self._BASE}/{path.lstrip('/')}"
        json_string = json.dumps(payload, ensure_ascii=True)
        LOGGER.debug(
            "Requesting '%s' with with headers: %s, payload: %s",
            url,
            self._headers,
            json_string,
        )
        resp = await fetch(
            url,
            method=HTTPMethod.POST,
            headers=self._headers,
            body=json_string,
        )
        LOGGER.debug("Vodafone API response for %s: HTTP %d", path, resp.status)

        if not resp.ok:
            await self._handle_api_error(resp, path)

        return await self._get_json_or_raise(resp, path)

    async def _handle_api_error(self, resp: Response, path: str) -> None:
        text = await resp.text()
        msg = f"HTTP {resp.status}\n{text[:300]}"
        raise VodafoneApiError(msg, path=path, status=resp.status)

    async def _get_json_or_raise(self, resp: Response, path: str) -> Any:
        try:
            json_data = await resp.json()
        except Exception as e:
            raise VodafoneApiError("Invalid JSON", path=path) from e

        LOGGER.debug("Vodafone API JSON for %s: %s", path, json_data)
        return json_data

    async def validate_address(self, address: VodafoneAddress) -> int:
        payload = address.model_dump(by_alias=True)

        data = await self._post_json("validateAddress", payload)
        if not data or not isinstance(data, list):
            raise VodafoneApiError(
                f"Unexpected payload\nGot: {data!r}",
                path="validateAddress",
            )

        first = data[0]
        if not isinstance(first, dict) or "addressId" not in first:
            raise VodafoneApiError("Missing addressId", path="validateAddress")

        LOGGER.debug("Validated address, got addressId: %s", first["addressId"])

        return int(first["addressId"])

    async def fault_info(self, address_id: int) -> list[FaultInfo]:
        data = await self._post_json("faultinfo", {"addressId": str(address_id)})

        try:
            ta = TypeAdapter(list[FaultInfo])
            fault_infos = ta.validate_python(data["faultInfos"])
        except Exception as e:
            raise VodafoneApiError("Unexpected payload", path="faultinfo") from e

        self._log_faults(fault_infos)
        return fault_infos

    @staticmethod
    def _log_faults(faults: list[FaultInfo]) -> None:
        if not faults:
            LOGGER.info("No faults found")
        else:
            for fault in faults:
                LOGGER.info("Retrieved fault info: %s", fault.to_message())
