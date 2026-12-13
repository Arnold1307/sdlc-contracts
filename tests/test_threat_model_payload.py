"""WS-25 T9 (sdlc-kette.md 6.3): spec.approved trägt optional threat_model_required und threat_model_present.

Beide Felder sind boolesch und optional. Die Regel „verlangt, aber nicht vorhanden → Lücke
THREAT_MODEL_MISSING“ wertet company-mcp aus, nicht das Schema. Bestehende Ereignisse ohne die Felder
bleiben gültig.
"""

import copy
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "payloads" / "spec-approved.payload.schema.json"
VALID_EVENT = ROOT / "fixtures" / "events" / "valid" / "spec-approved.json"

FLAGS = ("threat_model_required", "threat_model_present")


def _schema():
    return json.loads(SCHEMA.read_text("utf-8"))


def _payload():
    return copy.deepcopy(json.loads(VALID_EVENT.read_text("utf-8"))["payload"])


def _valid(payload) -> bool:
    try:
        jsonschema.validate(payload, _schema(), format_checker=jsonschema.FormatChecker())
    except jsonschema.ValidationError:
        return False
    return True


@pytest.mark.parametrize("required", [True, False])
@pytest.mark.parametrize("present", [True, False])
def test_both_flags_are_accepted_in_every_combination(required, present):
    payload = dict(_payload(), threat_model_required=required, threat_model_present=present)
    assert _valid(payload)


def test_flags_are_optional_so_existing_events_stay_valid():
    payload = _payload()
    assert not any(flag in payload for flag in FLAGS)
    assert _valid(payload)


def test_required_without_present_is_valid_at_schema_level():
    # Die Lücke entsteht erst in company-mcp; das Schema verlangt hier keine Kombination.
    assert _valid(dict(_payload(), threat_model_required=True))


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("value", ["ja", 1, None, "true"])
def test_non_boolean_flag_is_rejected(flag, value):
    assert not _valid(dict(_payload(), **{flag: value}))


def test_unknown_threat_field_is_still_rejected():
    assert not _valid(dict(_payload(), threat_model_status="ok"))


def test_schema_description_names_the_gap_code():
    assert "THREAT_MODEL_MISSING" in _schema()["description"]
