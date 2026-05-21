from __future__ import annotations

from typing import TYPE_CHECKING, Self

from pydantic import BaseModel, Field, field_validator, model_validator

if TYPE_CHECKING:
    from ty_extensions import Unknown


class VodafoneAddress(BaseModel):
    zip: str | None = None
    city: str | None = None
    street: str
    street_number: str = Field(alias="streetNumber")

    @model_validator(mode="after")
    def check_zip_or_city_given(self) -> Self:
        if not self.zip and not self.city:
            raise ValueError("Either zip or city must be provided")
        return self


class AppConfig(BaseModel):
    vodafone_api_key: str = Field(alias="VODAFONE_API_KEY")
    vodafone_address: VodafoneAddress = Field(alias="VODAFONE_ADDRESS_JSON")
    ntfy_base_url: str = Field(default="https://ntfy.sh", alias="NTFY_BASE_URL")
    ntfy_topic_prefix: str = Field(alias="NTFY_TOPIC_PREFIX")
    ntfy_topic_suffix: str = Field(default="vodafone-faults", alias="NTFY_TOPIC_SUFFIX")

    @field_validator("vodafone_address", mode="before")
    @classmethod
    def parse_vodafone_address(cls, value: Unknown) -> Unknown | VodafoneAddress:
        if isinstance(value, str):
            return VodafoneAddress.model_validate_json(value)
        return value

    @property
    def ntfy_topic(self) -> str:
        return f"{self.ntfy_topic_prefix}-{self.ntfy_topic_suffix}"
