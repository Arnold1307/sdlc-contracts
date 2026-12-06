"""Vorläufige Payload-Schemas für task.handoff und spec.approved.

Im Repo gibt es für beide Ereignisse keinen Sender-Code. Die Prüfung stützt sich deshalb nur auf die
Fixtures unter fixtures/events/valid/. Ändert sich das Payload, muss die Fixture und das Schema
gemeinsam angepasst werden, und der CHANGELOG bekommt einen Vermerk.
"""

import json
import re
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
EVENT_SCHEMA = json.loads((ROOT / "schemas" / "sdlc-event-v1.schema.json").read_text("utf-8"))
VALID_DIR = ROOT / "fixtures" / "events" / "valid"
PAYLOAD_DIR = ROOT / "schemas" / "payloads"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")

# Dateiname der Fixture -> (event_type, Payload-Schema, erwartete Payload-Schlüssel)
FIXTURES = {
    "task-handoff.json": (
        "task.handoff",
        "task-handoff.payload.schema.json",
        {"task_id", "target"},
    ),
    "spec-approved.json": (
        "spec.approved",
        "spec-approved.payload.schema.json",
        {"approved_by"},
    ),
}


def _load(path: Path):
    return json.loads(path.read_text("utf-8"))


def _schema(schema_name: str):
    return _load(PAYLOAD_DIR / schema_name)


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_envelope_matches_schema(name):
    event_type, _, _ = FIXTURES[name]
    data = _load(VALID_DIR / name)
    jsonschema.validate(data, EVENT_SCHEMA)
    assert data["event_type"] == event_type


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_keys_match_fixture(name):
    _, _, keys = FIXTURES[name]
    assert set(_load(VALID_DIR / name)["payload"]) == keys


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_schema_is_valid_and_marked_preliminary(name):
    _, schema_name, _ = FIXTURES[name]
    schema = _schema(schema_name)
    jsonschema.Draft202012Validator.check_schema(schema)
    assert "vorläufig" in schema["$comment"]
    assert "VORLÄUFIG" in schema["description"]


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_payload_matches_schema(name):
    _, schema_name, _ = FIXTURES[name]
    jsonschema.validate(_load(VALID_DIR / name)["payload"], _schema(schema_name))


@pytest.mark.parametrize("name", FIXTURES)
def test_schema_fields_match_fixture_keys(name):
    _, schema_name, keys = FIXTURES[name]
    schema = _schema(schema_name)
    assert set(schema["required"]) == keys
    assert set(schema["properties"]) == keys
    assert schema["additionalProperties"] is False


@pytest.mark.parametrize("name", FIXTURES)
def test_schema_rejects_each_missing_required_field(name):
    _, schema_name, _ = FIXTURES[name]
    schema = _schema(schema_name)
    base = _load(VALID_DIR / name)["payload"]
    for key in schema["required"]:
        payload = {k: v for k, v in base.items() if k != key}
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(payload, schema)


@pytest.mark.parametrize("name", FIXTURES)
def test_schema_rejects_unknown_field(name):
    _, schema_name, _ = FIXTURES[name]
    payload = dict(_load(VALID_DIR / name)["payload"])
    payload["unbekannt"] = "x"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, _schema(schema_name))


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_uses_only_example_org_addresses(name):
    text = (VALID_DIR / name).read_text("utf-8")
    for match in EMAIL.finditer(text):
        assert match.group(1) == "example.org", f"echte Domain in {name}: {match.group(0)}"
