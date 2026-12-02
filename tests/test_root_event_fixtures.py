import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
EVENT_SCHEMA = ROOT / "schemas" / "sdlc-event-v1.schema.json"
RECEIPT_SCHEMA = ROOT / "schemas" / "sdlc-receipt-v1.schema.json"
EVENTS = ROOT / "fixtures" / "events"
RECEIPTS = ROOT / "fixtures" / "receipts"


def _load(path: Path):
    return json.loads(path.read_text("utf-8"))


def _cases(directory: Path):
    return sorted(directory.glob("*.json"))


@pytest.mark.parametrize("path", _cases(EVENTS / "valid"), ids=lambda p: p.stem)
def test_valid_event_matches_schema(path):
    jsonschema.validate(_load(path), _load(EVENT_SCHEMA))


@pytest.mark.parametrize("path", _cases(EVENTS / "invalid"), ids=lambda p: p.stem)
def test_invalid_event_is_rejected(path):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_load(path), _load(EVENT_SCHEMA))


@pytest.mark.parametrize("path", _cases(RECEIPTS / "valid"), ids=lambda p: p.stem)
def test_valid_receipt_matches_schema(path):
    jsonschema.validate(_load(path), _load(RECEIPT_SCHEMA))


@pytest.mark.parametrize("path", _cases(RECEIPTS / "invalid"), ids=lambda p: p.stem)
def test_invalid_receipt_is_rejected(path):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_load(path), _load(RECEIPT_SCHEMA))


def test_fixture_sets_are_not_empty():
    assert len(_cases(EVENTS / "valid")) >= 2
    assert len(_cases(EVENTS / "invalid")) >= 3
    assert len(_cases(RECEIPTS / "valid")) >= 2
    assert len(_cases(RECEIPTS / "invalid")) >= 2


def test_pipeline_schemas_are_in_package():
    for name in ("agent-handoff", "report", "review-feedback"):
        assert (ROOT / "schemas" / f"{name}.schema.json").is_file()
