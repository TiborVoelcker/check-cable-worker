import logging
from typing import Any

from workers import WorkerEntrypoint

from app_state import app_state_manager
from check_cable import run_scheduled
from config import AppConfig
from ntfy_client import NtfyClient, ntfy_error_manager


class Default(WorkerEntrypoint):
    async def scheduled(self, *_args: Any) -> None:
        logging.basicConfig(level=logging.DEBUG)

        config = AppConfig.model_validate(self.env.to_py())
        ntfy_client = NtfyClient(config.ntfy_base_url, config.ntfy_topic)

        async with (
            ntfy_error_manager(config.ntfy_base_url, config.ntfy_topic),
            app_state_manager(self.env.STATE) as app_state,
        ):
            await run_scheduled(config, app_state, ntfy_client)
