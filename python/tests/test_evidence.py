import copy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "sdlc-evidence-v1.schema.json").read_text("utf-8"))
VALID = sorted((ROOT / "fixtures" / "evidence" / "valid").glob("*.json"))
INVALID = sorted((ROOT / "fixtures" / "evidence" / "invalid").glob("*.json"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)


def _load(path):
    return json.loads(path.read_text("utf-8"))


def _canonical_hash(doc):
    body = copy.deepcopy(doc)
    body["integrity"].pop("hash", None)
    canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def test_fixture_sets_are_not_empty():
    assert len(VALID) >= 2
    assert len(INVALID) >= 5


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_valid_fixture_matches_schema(path):
    VALIDATOR.validate(_load(path))


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.name)
def test_invalid_fixture_is_rejected(path):
    with pytest.raises(jsonschema.ValidationError):
        VALIDATOR.validate(_load(path))


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_integrity_hash_matches_canonical_form(path):
    doc = _load(path)
    assert doc["integrity"]["hash"] == _canonical_hash(doc)


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_status_matches_gaps(path):
    doc = _load(path)
    assert (doc["status"] == "complete") == (len(doc["gaps"]) == 0)


def test_with_gaps_chains_to_previous_release():
    complete = _load(ROOT / "fixtures" / "evidence" / "valid" / "complete.json")
    with_gaps = _load(ROOT / "fixtures" / "evidence" / "valid" / "with-gaps.json")
    assert complete["integrity"]["previous_hash"] is None
    assert with_gaps["integrity"]["previous_hash"] == complete["integrity"]["hash"]


def test_tampered_field_changes_hash():
    doc = _load(ROOT / "fixtures" / "evidence" / "valid" / "complete.json")
    tampered = copy.deepcopy(doc)
    tampered["changes"][0]["review_report"]["findings"]["high"] = 0
    assert _canonical_hash(tampered) != doc["integrity"]["hash"]


def test_e2e_not_passed_gap_code_is_accepted_by_schema():
    doc = _load(ROOT / "fixtures" / "evidence" / "valid" / "with-gaps.json")
    doc["gaps"].append({
        "code": "E2E_NOT_PASSED",
        "subject": "TASK-1 / bbbbbbb",
        "reason": "E2E-Teststufe fehlt oder fehlgeschlagen",
    })
    doc["integrity"]["hash"] = _canonical_hash(doc)
    VALIDATOR.validate(doc)


def test_threat_model_missing_gap_code_is_accepted_by_schema():
    doc = _load(ROOT / "fixtures" / "evidence" / "valid" / "with-gaps.json")
    doc["gaps"].append({
        "code": "THREAT_MODEL_MISSING",
        "subject": "SPEC-20",
        "reason": "Pflicht-Bedrohungsmodell (Risiken) fehlt in der Spec",
    })
    doc["integrity"]["hash"] = _canonical_hash(doc)
    VALIDATOR.validate(doc)
