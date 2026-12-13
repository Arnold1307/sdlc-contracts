"""Vertrag 2.2.0 (WS-25 T1, sdlc-kette.md 6.3): additive optionale Felder und neue Lückencodes.

Die Felder sind optional, bestehende Fixtures bleiben gültig. Die Tests prüfen, dass die neuen Felder
akzeptiert werden, dass ihre Typen und Muster greifen, und dass die neuen Lückencodes im Nachweis gelten.
"""

import copy
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = ROOT / "schemas" / "payloads"
EVIDENCE_SCHEMA = ROOT / "schemas" / "sdlc-evidence-v1.schema.json"
EVIDENCE_WITH_GAPS = ROOT / "fixtures" / "evidence" / "valid" / "with-gaps.json"

DIGEST = "sha256:" + "a" * 64
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def _schema(name: str):
    return json.loads((PAYLOADS / f"{name}.payload.schema.json").read_text("utf-8"))


TEST_COMPLETED = {
    "repo": "shop-backend",
    "commit": COMMIT,
    "stage": "e2e",
    "counts": {"passed": 10, "failed": 0, "skipped": 1, "quarantined": 2},
    "duration_seconds": 12.5,
    "test_run_id": "run-42",
    "artifact_digest": DIGEST,
}

RELEASE_DEPLOYED = {
    "release_id": "v3.3.0",
    "environment": "production",
    "commit_range": {"from": COMMIT, "to": COMMIT},
    "image_digest": DIGEST,
    "merged_tasks": ["TASK-1"],
    "deployment_id": "dep-7",
    "policy": "standard-gates",
    "flags_active": ["new-checkout"],
    "spec_refs": ["WS-01"],
}

ROLLED_BACK = {
    "release_id": "v3.3.0",
    "environment": "production",
    "from_version": "v3.3.0",
    "to_version": "v3.2.0",
    "reason": "Fehlerquote",
    "trigger": "sentinel-burn-rate",
    "from_digest": DIGEST,
    "to_digest": DIGEST,
    "deployment_id": "dep-8",
}

INCIDENT_CLOSED = {
    "incident_id": "INC-2026-17",
    "severity": "P2",
    "summary": "Fehlerquote nach Deploy",
    "ursache": "Migration ohne Expand/Contract",
    "lehren": ["Migrationsprüfung verpflichtend"],
    "betroffener_dienst": "shop-backend",
    "follow_up_ideas": ["Expand/Contract-Prüfung in Slipway"],
    "caused_by_deployment": True,
    "deployment_id": "dep-7",
}


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        ("test-completed", TEST_COMPLETED),
        ("release-deployed", RELEASE_DEPLOYED),
        ("release-rolled-back", ROLLED_BACK),
        ("incident-closed", INCIDENT_CLOSED),
    ],
)
def test_extended_payload_is_accepted(schema, payload):
    jsonschema.validate(payload, _schema(schema))


@pytest.mark.parametrize(
    ("schema", "payload", "field", "value"),
    [
        ("test-completed", TEST_COMPLETED, "counts", {"passed": 1, "failed": 0, "skipped": 0, "quarantined": -1}),
        ("test-completed", TEST_COMPLETED, "artifact_digest", "sha256:kurz"),
        ("release-deployed", RELEASE_DEPLOYED, "flags_active", "new-checkout"),
        ("release-deployed", RELEASE_DEPLOYED, "spec_refs", [""]),
        ("release-rolled-back", ROLLED_BACK, "from_digest", "md5:" + "a" * 32),
        ("incident-closed", INCIDENT_CLOSED, "caused_by_deployment", "ja"),
        ("incident-closed", INCIDENT_CLOSED, "follow_up_ideas", [""]),
    ],
)
def test_extended_field_rejects_wrong_value(schema, payload, field, value):
    bad = copy.deepcopy(payload)
    bad[field] = value
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, _schema(schema))


def test_extended_fields_are_optional():
    for schema, payload in [
        ("test-completed", TEST_COMPLETED),
        ("release-deployed", RELEASE_DEPLOYED),
        ("release-rolled-back", ROLLED_BACK),
        ("incident-closed", INCIDENT_CLOSED),
    ]:
        base_keys = set(_schema(schema)["required"])
        minimal = {k: v for k, v in payload.items() if k in base_keys}
        jsonschema.validate(minimal, _schema(schema))


NEW_GAP_CODES = [
    "DESIGN_NOT_APPROVED",
    "PROVENANCE_MISSING",
    "SECURITY_GATE_FAILED",
    "EXCEPTION_EXPIRED",
    "DEPLOYED_WITHOUT_GATE3",
]


@pytest.mark.parametrize("code", NEW_GAP_CODES)
def test_new_gap_code_is_accepted_in_evidence(code):
    doc = json.loads(EVIDENCE_WITH_GAPS.read_text("utf-8"))
    doc["gaps"] = [{"code": code, "subject": "release v3.3.0", "reason": "Nachweis fehlt"}]
    jsonschema.validate(doc, json.loads(EVIDENCE_SCHEMA.read_text("utf-8")))


def test_unknown_gap_code_is_still_rejected():
    doc = json.loads(EVIDENCE_WITH_GAPS.read_text("utf-8"))
    doc["gaps"] = [{"code": "NICHT_DEFINIERT", "subject": "x", "reason": "y"}]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, json.loads(EVIDENCE_SCHEMA.read_text("utf-8")))
