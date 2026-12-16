from datetime import UTC, datetime
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class IncomingRecordV1(BaseModel):
    """Versioned contract for one incoming event."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    schema_version: int = Field(default=1, ge=1)
    event_id: str = Field(min_length=1, max_length=128)
    source: str = Field(min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = None
    amount: float = Field(ge=0)
    occurred_at: datetime
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("occurred_at")
    @classmethod
    def ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)


# Backward-compatible alias for the existing pipeline.
IncomingRecord = IncomingRecordV1


class StoredRecord(BaseModel):
    event_id: str
    schema_version: int
    source: str
    amount: float
    occurred_at: datetime
    payload: dict[str, Any]

SCHEMA_REGISTRY = {
    1: IncomingRecordV1,
}