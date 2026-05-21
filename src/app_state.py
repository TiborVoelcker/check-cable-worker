from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, Field

from utils import error

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


STATE_KV_STORE_KEY = "state"


class KVStore(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def put(self, key: str, value: str) -> None: ...


class FaultInfo(BaseModel):
    fault_id: int = Field(alias="faultId")
    affected_services: str = Field(alias="affectedServices")
    service_type: str = Field(alias="serviceType")
    category: str
    description: str
    text: str

    def to_message(self) -> str:
        header = f"Fault {self.fault_id} - {self.affected_services}"
        details = "\n".join(
            filter(None, [self.description.strip(), self.text.strip()]),
        )
        return f"{header}\n{details}".strip()

    def __hash__(self) -> int:
        return self.fault_id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FaultInfo):
            return NotImplemented
        return self.fault_id == other.fault_id


class AppState(BaseModel):
    address_id: int | None = None
    prev_fault_infos: list[FaultInfo] = Field(default_factory=list)
    last_run_errored: bool = False

    @classmethod
    async def load(cls, kv: KVStore) -> AppState:
        state_json = await kv.get(STATE_KV_STORE_KEY)
        if state_json:
            return cls.model_validate_json(state_json)
        return cls()

    async def save(self, kv: KVStore) -> None:
        await kv.put(STATE_KV_STORE_KEY, self.model_dump_json())


@asynccontextmanager
async def app_state_manager(kv: KVStore) -> AsyncGenerator[AppState]:
    state = await AppState.load(kv)
    try:
        yield state
    except Exception as e:
        state.last_run_errored = True
        error("Error during scheduled run: %s", e)
        raise
    else:
        state.last_run_errored = False
    finally:
        await state.save(kv)
