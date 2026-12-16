from datetime import UTC, datetime

from app.quality import detect_anomalies


def test_detects_large_amount():
    record = {
        "amount": 2_000_000,
        "occurred_at": datetime.now(UTC),
        "source": "api",
    }
    assert "amount_above_business_threshold" in detect_anomalies(record)
