import json

from app.quarantine import Quarantine


def test_quarantine_creates_jsonl(tmp_path):
    path = tmp_path / "dead-letter.jsonl"

    queue = Quarantine(str(path))

    queue.put(
        {"event_id": "bad-1"},
        ["invalid_record"],
        "run-1",
    )

    item = json.loads(path.read_text(encoding="utf-8").strip())

    assert item["record"]["event_id"] == "bad-1"
    assert item["reasons"] == ["invalid_record"]
    assert item["run_id"] == "run-1"


def test_quarantine_appends_records(tmp_path):
    path = tmp_path / "dead-letter.jsonl"
    queue = Quarantine(str(path))

    queue.put({"event_id": "bad-1"}, ["invalid"], "run-1")
    queue.put({"event_id": "bad-2"}, ["invalid"], "run-1")

    lines = path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2


def test_quarantine_creates_parent_directory(tmp_path):
    path = tmp_path / "nested" / "data" / "quarantine.jsonl"

    queue = Quarantine(str(path))
    queue.put({"event_id": "bad-1"}, ["invalid"], "run-1")

    assert path.exists()
