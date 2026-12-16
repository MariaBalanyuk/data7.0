import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class Quarantine:
    """Append-only dead-letter queue; each line is one independently recoverable event."""

    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def put(self, raw: Any, reasons: list[str], run_id: str):
        item = {
            "quarantined_at": datetime.now(UTC).isoformat(),
            "run_id": run_id,
            "reasons": reasons,
            "record": raw,
        }
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(item, ensure_ascii=False, default=str) + "\n")
