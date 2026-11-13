"""Tests für schemas/agent-handoff.schema.json (Pruefstand -> Agenten-Review, handoff_version 1).

Geprüft wird vor allem das optionale Feld source.merge_commit: fehlt es, ist das Dokument gültig;
ist es gesetzt, muss es ein Hex-Hash aus 7 bis 64 Kleinbuchstaben sein (Muster aus dem Schema).
"""

import copy
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "agent-handoff.schema.json").read_text("utf-8"))

HANDOFF = {
    "handoff_version": 1,
    "source": {
        "system": "pruefstand",
        "project": "speclab",
        "commit_sha": "abcdef1234567",
    },
    "report": {},
    "delivery": {"status": "prepared", "human_review_required": True},
}


def _with_merge_commit(value):
    doc = copy.deepcopy(HANDOFF)
    doc["source"]["merge_commit"] = value
    return doc


def test_schema_is_valid_draft_2020_12():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


def test_handoff_without_merge_commit_is_valid():
    jsonschema.validate(HANDOFF, SCHEMA)


@pytest.mark.parametrize("value", ["bbbbbbb", "0123456789abcdef", "a" * 64])
def test_merge_commit_with_7_to_64_lowercase_hex_is_valid(value):
    jsonschema.validate(_with_merge_commit(value), SCHEMA)


@pytest.mark.parametrize(
    "value",
    [
        "abc123",  # 6 Zeichen, zu kurz
        "a" * 65,  # 65 Zeichen, zu lang
        "ABCDEF1",  # Großbuchstaben
        "bbbbbbg",  # kein Hex-Zeichen
        "bbb bbb1",  # Leerzeichen
        "",  # leer
    ],
)
def test_invalid_merge_commit_is_rejected(value):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_with_merge_commit(value), SCHEMA)
