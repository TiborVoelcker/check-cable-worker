from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import TypeAdapter

from app_state import FaultInfo
from utils import FetchError, debug, info, post

if TYPE_CHECKING:
    from config import VodafoneAddress


class VodafoneApiError(FetchError):
    pass


class VodafoneClient:
    _BASE = "https://eu3.api.vodafone.com/netassistant/v1"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

        self._headers = {
            "x-apikey": self._api_key,
            "content-type": "application/json",
            "accept": "application/json",
        }

    async def validate_address(self, address: VodafoneAddress) -> int:
        url = f"{self._BASE}/validateAddress"
        payload = address.model_dump(by_alias=True)

        data = await post(url, payload, self._headers, return_json=True)
        if not data or not isinstance(data, list):
            raise VodafoneApiError(
                f"Unexpected payload\nGot: {data!r}",
                path="validateAddress",
            )

        first = data[0]
        if not isinstance(first, dict) or "addressId" not in first:
            raise VodafoneApiError("Missing addressId", path="validateAddress")

        debug("Validated address, got addressId: %s", first["addressId"])

        return int(first["addressId"])

    async def fault_info(self, address_id: int) -> list[FaultInfo]:
        url = f"{self._BASE}/faultinfo"
        payload = {"addressId": str(address_id)}

        data = await post(url, payload, self._headers, return_json=True)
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
            info("No faults found")
        else:
            for fault in faults:
                info("Retrieved fault info: %s", fault.to_message())
