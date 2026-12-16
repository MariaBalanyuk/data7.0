from datetime import UTC, datetime, timedelta
from typing import Any

import great_expectations as gx
import pandas as pd

from app.config import settings


def detect_anomalies(record: dict[str, Any]) -> list[str]:
    anomalies: list[str] = []

    amount = record.get("amount")

    if amount is None:
        anomalies.append("missing_amount")
    elif amount > settings.max_amount:
        anomalies.append("amount_above_business_threshold")

    occurred_at = record.get("occurred_at")

    if occurred_at is None:
        anomalies.append("missing_event_timestamp")
    else:
        now = datetime.now(UTC)
        max_future = now + timedelta(days=settings.max_future_days)

        if occurred_at > max_future:
            anomalies.append("event_timestamp_too_far_in_future")

    source = record.get("source")

    if not isinstance(source, str) or not source.strip():
        anomalies.append("empty_source")

    event_id = record.get("event_id")

    if not isinstance(event_id, str) or not event_id.strip():
        anomalies.append("empty_event_id")

    return anomalies


def run_great_expectations(records: list[dict]) -> dict:
    """
    Validate a batch using Great Expectations 1.x.
    """

    if not records:
        return {
            "success": True,
            "evaluated_records": 0,
            "failed_expectations": [],
        }

    frame = pd.DataFrame(
        [
            {
                "event_id": record["event_id"],
                "source": record["source"],
                "amount": record["amount"],
                "schema_version": record["schema_version"],
            }
            for record in records
        ]
    )

    validator = gx.from_pandas(frame)

    results = [
        validator.expect_column_values_to_not_be_null("event_id"),
        validator.expect_column_values_to_not_be_null("source"),
        validator.expect_column_values_to_be_between(
            "amount",
            min_value=0,
            max_value=settings.max_amount,
        ),
        validator.expect_column_values_to_be_in_set(
            "schema_version",
            value_set=[settings.schema_version],
        ),
    ]

    failed = [result.expectation_config.type for result in results if not result.success]

    return {
        "success": len(failed) == 0,
        "evaluated_records": len(records),
        "failed_expectations": failed,
    }
