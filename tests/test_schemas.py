from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.schemas import IncomingRecordV1


def valid_record():
    return {
        "schema_version": 1,
        "event_id": "evt-1",
        "source": "unit-test",
        "email": "person@example.com",
        "amount": 12.5,
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": {"kind": "purchase"},
    }


def test_valid_record_parses():
    record = IncomingRecordV1.model_validate(valid_record())

    assert record.event_id == "evt-1"
    assert record.schema_version == 1


def test_negative_amount_is_rejected():
    data = valid_record()
    data["amount"] = -1

    with pytest.raises(ValidationError):
        IncomingRecordV1.model_validate(data)


def test_unknown_field_is_rejected():
    data = valid_record()
    data["unexpected_field"] = "unknown"

    with pytest.raises(ValidationError):
        IncomingRecordV1.model_validate(data)


def test_invalid_email_is_rejected():
    data = valid_record()
    data["email"] = "not-an-email"

    with pytest.raises(ValidationError):
        IncomingRecordV1.model_validate(data)


def test_naive_datetime_becomes_utc():
    data = valid_record()
    data["occurred_at"] = "2026-01-01T12:00:00"

    record = IncomingRecordV1.model_validate(data)

    assert record.occurred_at.tzinfo is not None
    assert record.occurred_at.utcoffset().total_seconds() == 0


def test_extra_payload_fields_are_allowed():
    data = valid_record()
    data["payload"]["custom"] = "value"

    record = IncomingRecordV1.model_validate(data)

    assert record.payload["custom"] == "value"
