import psycopg
from psycopg.types.json import Jsonb

from app.config import settings

DDL = """
CREATE TABLE IF NOT EXISTS pipeline_events (
    event_id TEXT PRIMARY KEY,
    schema_version INTEGER NOT NULL,
    source TEXT NOT NULL,
    amount DOUBLE PRECISION NOT NULL CHECK (amount >= 0),
    occurred_at TIMESTAMPTZ NOT NULL,
    payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

UPSERT_QUERY = """
INSERT INTO pipeline_events
    (event_id, schema_version, source, amount, occurred_at, payload)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (event_id) DO UPDATE SET
    schema_version = EXCLUDED.schema_version,
    source = EXCLUDED.source,
    amount = EXCLUDED.amount,
    occurred_at = EXCLUDED.occurred_at,
    payload = EXCLUDED.payload,
    ingested_at = NOW()
"""


def connect():
    return psycopg.connect(settings.database_url)


def initialize_database():
    with connect() as conn:
        conn.execute(DDL)


def upsert_records(records: list[dict]) -> int:
    """
    Insert or update multiple records in one transaction.
    """

    if not records:
        return 0

    parameters = [
        (
            record["event_id"],
            record["schema_version"],
            record["source"],
            record["amount"],
            record["occurred_at"],
            Jsonb(record["payload"]),
        )
        for record in records
    ]

    with connect() as conn:
        conn.executemany(UPSERT_QUERY, parameters)

    return len(records)


def upsert_record(record: dict) -> int:
    """
    Backward-compatible single-record interface.
    """

    return upsert_records([record])
