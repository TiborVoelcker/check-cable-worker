from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from utils import debug, info
from vodafone import VodafoneApiError, VodafoneClient

if TYPE_CHECKING:
    from app_state import AppState
    from config import AppConfig
    from ntfy_client import NtfyClient

KV_ADDRESS_ID = "vodafone:address_id"
KV_FAULT_STATE = "vodafone:fault_state"
KV_LAST_ERROR = "vodafone:last_error"

ERROR_COOLDOWN_MS = 6 * 60 * 60 * 1000  # 6 hours


async def run_scheduled(
    config: AppConfig,
    app_state: AppState,
    ntfy_client: NtfyClient,
) -> None:
    vodafone = VodafoneClient(config.vodafone_api_key)

    if not app_state.address_id:
        address_id = await vodafone.validate_address(config.vodafone_address)
        app_state.address_id = address_id

    try:
        faults = await vodafone.fault_info(app_state.address_id)
    except VodafoneApiError as e:
        if e.status == HTTPStatus.BAD_REQUEST:
            # Cached addressId may be stale; re-validate once and retry.
            address_id = await vodafone.validate_address(config.vodafone_address)
            app_state.address_id = address_id
            faults = await vodafone.fault_info(address_id)
        else:
            raise

    curr_faults = set(faults)
    debug("Current fault IDs:", [fault.fault_id for fault in curr_faults])

    prev_faults = set(app_state.prev_fault_infos)
    debug("Previous fault IDs:", [fault.fault_id for fault in prev_faults])

    old_faults = curr_faults & prev_faults
    info(f"Found {len(old_faults)} old faults")

    resolved_faults = prev_faults - curr_faults
    info(f"Found {len(resolved_faults)} resolved faults")
    for fault in resolved_faults:
        await ntfy_client.publish(
            title=f"Vodafone: Fault {fault.fault_id} resolved",
            message=fault.to_message(),
            tags=["vodafone", "cable", "white_check_mark"],
            priority=2,
        )
    new_faults = curr_faults - prev_faults
    info(f"Found {len(new_faults)} new faults")
    for fault in new_faults:
        await ntfy_client.publish(
            title=f"Vodafone: New fault {fault.fault_id}",
            message=fault.to_message(),
            tags=["vodafone", "cable", "rotating_light"],
            priority=3,
        )

    app_state.prev_fault_infos = faults
