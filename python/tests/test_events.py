import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import UUID

import jsonschema
import pytest

from sdlc_contracts.events import Receipt, ReceiptStatus, SdlcEvent

ROOT = Path(__file__).resolve().parents[2]
EVENT_SCHEMA = json.loads((ROOT / "schemas" / "sdlc-event-v1.schema.json").read_text("utf-8"))
RECEIPT_SCHEMA = json.loads((ROOT / "schemas" / "sdlc-receipt-v1.schema.json").read_text("utf-8"))
EVENT_FIXTURES = sorted((ROOT / "fixtures" / "events" / "valid").glob("*.json"))
RECEIPT_FIXTURES = sorted((ROOT / "fixtures" / "receipts" / "valid").glob("*.json"))

EVENT_ID = UUID("3f2504e0-4f89-41d3-9a0c-0305e82c3301")
OCCURRED = datetime(2026, 11, 8, 9, 30, tzinfo=timezone.utc)
NOW = OCCURRED


def _event(**overrides):
    data = {
        "event_id": EVENT_ID,
        "event_type": "spec.approved",
        "occurred_at": OCCURRED,
        "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
        "source": {"system": "speclab", "instance": "speclab-prod-1"},
        "spec_ref": None,
        "payload": {},
    }
    data.update(overrides)
    return SdlcEvent(**data)


def test_rejected_without_reason_raises_value_error():
    with pytest.raises(ValueError):
        Receipt.rejected(EVENT_ID, "actor", None, NOW)


def test_rejected_with_empty_reason_raises_value_error():
    with pytest.raises(ValueError):
        Receipt.rejected(EVENT_ID, "actor", "", NOW)


def test_rejected_keeps_reason():
    r = Receipt.rejected(EVENT_ID, "actor", "MISSING_CHECKSUM", NOW)
    assert r.status is ReceiptStatus.REJECTED
    assert r.reason == "MISSING_CHECKSUM"


def test_trace_id_must_be_lowercase_hex_32():
    with pytest.raises(ValueError):
        _event(trace_id="4BF92F3577B34DA6A3CE929D0E0E4736")
    with pytest.raises(ValueError):
        _event(trace_id="4bf92f3577b34da6a3ce929d0e0e47")


def test_event_type_must_be_dotted():
    with pytest.raises(ValueError):
        _event(event_type="approved")


def test_receipt_status_wire_values():
    assert ReceiptStatus.ACCEPTED.value == "accepted"
    assert ReceiptStatus.DUPLICATE.value == "duplicate"
    assert ReceiptStatus.REJECTED.value == "rejected"


def test_receipt_to_dict_omits_reason_unless_rejected():
    r = Receipt.accepted(EVENT_ID, "actor", NOW)
    assert "reason" not in r.to_dict()
    assert r.to_dict()["status"] == "accepted"


def test_receipt_from_dict_rejects_unknown_status():
    with pytest.raises(ValueError):
        Receipt.from_dict({
            "event_id": str(EVENT_ID),
            "receiver": "actor",
            "status": "pending",
            "received_at": OCCURRED.isoformat(),
        })


@pytest.mark.parametrize("path", EVENT_FIXTURES, ids=lambda p: p.stem)
def test_event_fixture_roundtrip_matches_schema(path):
    event = SdlcEvent.from_dict(json.loads(path.read_text("utf-8")))
    jsonschema.validate(event.to_dict(), EVENT_SCHEMA)
    assert SdlcEvent.from_dict(event.to_dict()) == event


@pytest.mark.parametrize("path", RECEIPT_FIXTURES, ids=lambda p: p.stem)
def test_receipt_fixture_roundtrip_matches_schema(path):
    receipt = Receipt.from_dict(json.loads(path.read_text("utf-8")))
    jsonschema.validate(receipt.to_dict(), RECEIPT_SCHEMA)
    assert Receipt.from_dict(receipt.to_dict()) == receipt
