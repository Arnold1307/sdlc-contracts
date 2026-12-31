"""Ereignis-Fixtures test.completed, release.deployed, release.rolled_back (WS-21 T6, WS-22 T4).

Jede Datei muss gegen den Umschlag sdlc-event-v1.schema.json passen und ihr Payload gegen das
vorläufige Payload-Schema unter schemas/payloads/. Die Dateinamen stehen fest, damit eine fehlende
Fixture rot wird und nicht still aus der Auswahl fällt.
"""

import json
import re
from pathlib import Path

import jsonschema
import pytest

from sdlc_contracts.events import SdlcEvent

ROOT = Path(__file__).resolve().parents[2]
EVENT_SCHEMA = json.loads((ROOT / "schemas" / "sdlc-event-v1.schema.json").read_text("utf-8"))
VALID_DIR = ROOT / "fixtures" / "events" / "valid"
PAYLOAD_DIR = ROOT / "schemas" / "payloads"

FIXTURES = {
    "test-completed.json": "test.completed",
    "release-deployed.json": "release.deployed",
    "release-rolled-back.json": "release.rolled_back",
}
PAYLOAD_SCHEMAS = {
    "test.completed": "test-completed.payload.schema.json",
    "release.deployed": "release-deployed.payload.schema.json",
    "release.rolled_back": "release-rolled-back.payload.schema.json",
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def _load(path: Path):
    return json.loads(path.read_text("utf-8"))


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_file_exists(name):
    assert (VALID_DIR / name).is_file(), f"Fixture fehlt: {name}"


@pytest.mark.parametrize("name", FIXTURES)
def test_envelope_matches_schema(name):
    data = _load(VALID_DIR / name)
    jsonschema.validate(data, EVENT_SCHEMA)
    assert data["event_type"] == FIXTURES[name]


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_roundtrips_through_sdlc_event(name):
    event = SdlcEvent.from_dict(_load(VALID_DIR / name))
    assert SdlcEvent.from_dict(event.to_dict()) == event


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_matches_preliminary_payload_schema(name):
    event_type = FIXTURES[name]
    schema = _load(PAYLOAD_DIR / PAYLOAD_SCHEMAS[event_type])
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(_load(VALID_DIR / name)["payload"], schema)


@pytest.mark.parametrize("event_type", PAYLOAD_SCHEMAS)
def test_payload_schema_rejects_missing_required_field(event_type):
    schema = _load(PAYLOAD_DIR / PAYLOAD_SCHEMAS[event_type])
    fixture = next(name for name, et in FIXTURES.items() if et == event_type)
    payload = dict(_load(VALID_DIR / fixture)["payload"])
    required = schema["required"]
    del payload[required[0]]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, schema)


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_uses_only_example_org_addresses(name):
    text = (VALID_DIR / name).read_text("utf-8")
    for match in EMAIL.finditer(text):
        assert match.group(1) == "example.org", f"echte Domain in {name}: {match.group(0)}"
