from uuid import uuid4

from pydantic import ValidationError

from app.compat import check_compatibility
from app.config import settings
from app.database import initialize_database, upsert_records
from app.logging_config import configure_logging, log
from app.quality import detect_anomalies, run_great_expectations
from app.quarantine import Quarantine
from app.schemas import SCHEMA_REGISTRY
from app.source import fetch_records


def validation_error_reasons(exc: ValidationError) -> list[str]:
    """
    Return safe validation details without exposing input values.
    """

    return [
        f"validation_error:{'.'.join(map(str, error['loc']))}:{error['type']}"
        for error in exc.errors()
    ]


def run_pipeline(
    raw_records: list[dict] | None = None,
) -> dict:

    configure_logging(settings.log_level)

    run_id = str(uuid4())

    # STEP 1: Compatibility check.
    # Must happen before network access or DB writes.

    versions = check_compatibility()

    log.info(
        "compatibility_check_passed",
        run_id=run_id,
        versions=versions,
    )

    # STEP 2: Fetch data.

    records = raw_records if raw_records is not None else fetch_records()

    quarantine = Quarantine(settings.quarantine_path)

    accepted = []
    quarantined = 0

    # STEP 3: Schema validation and anomaly detection.

    for index, raw in enumerate(records):
        try:
            if not isinstance(raw, dict):
                raise ValueError("record_must_be_object")

            schema_version = raw.get(
                "schema_version",
                1,
            )

            schema = SCHEMA_REGISTRY.get(schema_version)

            if schema is None:
                quarantine.put(
                    raw,
                    ["unsupported_schema_version"],
                    run_id,
                )

                quarantined += 1

                log.warning(
                    "record_quarantined",
                    run_id=run_id,
                    record_index=index,
                    reason="unsupported_schema_version",
                )

                continue

            parsed = schema.model_validate(raw)

            if parsed.schema_version != settings.schema_version:
                quarantine.put(
                    raw,
                    ["schema_version_mismatch"],
                    run_id,
                )

                quarantined += 1
                continue

            record = parsed.model_dump()

            anomalies = detect_anomalies(record)

            if anomalies:
                quarantine.put(
                    raw,
                    anomalies,
                    run_id,
                )

                quarantined += 1

                log.warning(
                    "record_quarantined",
                    run_id=run_id,
                    record_index=index,
                    reasons=anomalies,
                )

                continue

            accepted.append(record)

        except ValidationError as exc:
            reasons = validation_error_reasons(exc)

            quarantine.put(
                raw,
                reasons,
                run_id,
            )

            quarantined += 1

            log.warning(
                "schema_validation_failed",
                run_id=run_id,
                record_index=index,
                reasons=reasons,
            )

        except (TypeError, ValueError) as exc:
            reason = type(exc).__name__

            quarantine.put(
                raw,
                [reason],
                run_id,
            )

            quarantined += 1

            log.warning(
                "record_processing_failed",
                run_id=run_id,
                record_index=index,
                error_type=reason,
            )

    # STEP 4: Dataset-level validation.

    gx_result = run_great_expectations(accepted)

    if not gx_result["success"]:
        for record in accepted:
            quarantine.put(
                record,
                ["great_expectations_batch_failure"],
                run_id,
            )

        quarantined += len(accepted)
        accepted = []

        log.error(
            "batch_quality_validation_failed",
            run_id=run_id,
            failed_expectations=gx_result["failed_expectations"],
        )

    # STEP 5: Database ingestion.

    if accepted:
        initialize_database()

        inserted = upsert_records(accepted)

    else:
        inserted = 0

    # STEP 6: Pipeline summary.

    summary = {
        "run_id": run_id,
        "fetched": len(records),
        "accepted": len(accepted),
        "quarantined": quarantined,
        "inserted": inserted,
        "great_expectations": gx_result,
    }

    log.info(
        "pipeline_finished",
        **summary,
    )

    return summary
