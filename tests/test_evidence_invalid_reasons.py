"""Jede ungültige Nachweis-Fixture scheitert aus dem beabsichtigten Grund.

Ohne diese Prüfung würde eine Fixture auch aus einem Zufallsgrund durchfallen
(etwa wegen eines falschen Hashes) und trotzdem als "abgelehnt" gelten.
"""

import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "sdlc-evidence-v1.schema.json").read_text("utf-8"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)

# Fixture -> erwarteter Pfad im Dokument und Fragment der Fehlermeldung
EXPECTED = {
    "complete-with-gaps.json": ("gaps", "expected to be empty"),
    "criterion-id-malformed.json": ("specs/0/criteria/0/id", "does not match"),
    "hash-malformed.json": ("integrity/hash", "does not match"),
    "missing-integrity.json": ("", "'integrity' is a required property"),
    "review-findings-negative.json": ("changes/0/review_report/findings/high", "less than the minimum"),
    "unknown-gap-code.json": ("gaps/0/code", "is not one of"),
    "with-gaps-but-empty-gaps.json": ("gaps", "should be non-empty"),
}


def _first_error(path: Path):
    """Liefert den aussagekräftigsten Fehler. best_match steigt in oneOf/anyOf-Verschachtelungen hinab."""
    doc = json.loads(path.read_text("utf-8"))
    errors = list(VALIDATOR.iter_errors(doc))
    return jsonschema.exceptions.best_match(errors) if errors else None


def test_every_invalid_fixture_has_an_expectation():
    on_disk = {p.name for p in (ROOT / "fixtures" / "evidence" / "invalid").glob("*.json")}
    assert on_disk == set(EXPECTED), "Neue oder umbenannte ungültige Fixture ohne Erwartung"


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_invalid_fixture_fails_for_its_intended_reason(name):
    path = ROOT / "fixtures" / "evidence" / "invalid" / name
    error = _first_error(path)
    assert error is not None, f"{name} wird vom Schema nicht abgelehnt"
    location, fragment = EXPECTED[name]
    actual = "/".join(str(p) for p in error.absolute_path)
    assert actual == location, f"{name}: Fehler bei '{actual}', erwartet '{location}'"
    assert fragment in error.message, f"{name}: Meldung '{error.message[:120]}' ohne '{fragment}'"
