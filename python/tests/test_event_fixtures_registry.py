"""Ereignis-Fixtures für Sender ohne Vertragsdatei: llm.run, budget.warning, model.changed, alert.firing, alert.resolved,
review.started, review.failed, review.completed, wiki.updated.

Quellen (nur gelesen, company-mcp/backend/src/main/java/de/papplic/ccr/):
- llm.run: gateway/LlmRunEvent.java (fromLedger)
- budget.warning: gateway/BudgetGuard.java (warningEnvelope)
- model.changed: gateway/ModelChangedPublisher.java (envelope)
- alert.firing, alert.resolved: incidents/AlertmanagerEventMapper.java
Quellen (nur gelesen, Workspace):
- review.completed: Pipeline/src/pruefstand/events.py (build_review_completed_event)
- wiki.updated: geplanter Sender company-brain, Modul wiki (Form unverändert vom früheren Code-Wiki-Sender
  übernommen; company-brain sendet das Ereignis noch nicht)
- release.deployed, release.rolled_back: sdlc-plattform/.github/workflows/deploy.yml (jq payload builders)

Jede Fixture muss gegen sdlc-event-v1.schema.json passen, ihr Payload gegen das vorläufige Payload-Schema
unter schemas/payloads/. Ereignistyp, source.system und Payload-Schlüssel müssen dem Sender entsprechen.
"""

import hashlib
import json
import re
import uuid
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
EVENT_SCHEMA = json.loads((ROOT / "schemas" / "sdlc-event-v1.schema.json").read_text("utf-8"))
VALID_DIR = ROOT / "fixtures" / "events" / "valid"
PAYLOAD_DIR = ROOT / "schemas" / "payloads"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")

# Payload-Schlüssel laut Sender (LlmRunEvent.fromLedger, BudgetGuard.warningEnvelope,
# AlertmanagerEventMapper.toEvent)
LLM_RUN_KEYS = {
    "run_id", "tenant_id", "lauf_ref", "source_system", "alias", "model_id", "data_classification",
    "trace_id", "spec_ref", "task_ref", "prompt_sha256", "fallback_used", "prompt_tokens",
    "completion_tokens", "cost_eur", "duration_ms", "status",
}
BUDGET_WARNING_KEYS = {"tenant_id", "project_id", "year_month", "limit_eur", "spent_eur", "ratio"}
MODEL_CHANGED_KEYS = {"tenant_id", "alias", "data_classification", "old_model_id", "new_model_id"}
SKILL_PUBLISH_REQUESTED_KEYS = {
    "tenant_id", "submission_id", "submission_key", "skill_name", "proposed_version", "author_id",
}
ALERT_KEYS = {"alertname", "service", "severity", "fingerprint", "starts_at"}
# pruefstand/events.py (run_id korreliert den Lauf; task_ref und merge_commit nur, wenn bekannt)
REVIEW_COMPLETED_KEYS = {
    "project", "commit_sha", "rule_version", "findings_total", "findings_by_severity", "report_sha256",
    "run_id", "task_ref", "merge_commit",
}
REVIEW_COMPLETED_OPTIONAL = {"run_id", "task_ref", "merge_commit"}
REVIEW_STARTED_KEYS = {"run_id"}
REVIEW_FAILED_KEYS = {"run_id", "failure_code"}
# company-brain, Modul wiki (geplant; spec_ref nur, wenn vorhanden)
WIKI_UPDATED_KEYS = {"page", "revision", "spec_ref"}
WIKI_UPDATED_OPTIONAL = {"spec_ref"}
# Release payloads are produced by sdlc-plattform/.github/workflows/deploy.yml.
RELEASE_DEPLOYED_KEYS = {"release_id", "service", "environment", "commit_range", "image_digest", "merged_tasks"}
RELEASE_ROLLED_BACK_KEYS = {"release_id", "service", "environment", "from_version", "to_version", "reason"}
INCIDENT_CLOSED_KEYS = {
    "incident_id", "severity", "summary", "ursache", "lehren", "betroffener_dienst",
    "release_id", "spec_ref", "ticket_url", "behebung",
}
INCIDENT_CLOSED_OPTIONAL = {"release_id", "spec_ref", "ticket_url", "behebung"}
IDEA_ACCEPTED_KEYS = {
    "idea_ref", "title", "problem", "target_group", "expected_outcome", "score",
    "submission_count", "decided_by", "decision_reason", "links",
}
IDEA_REJECTED_KEYS = {"idea_ref", "decided_by", "decision_reason"}

# Dateiname: (event_type, source.system, Payload-Schlüssel, Payload-Schema)
FIXTURES = {
    "llm-run.json": ("llm.run", "company-mcp", LLM_RUN_KEYS, "llm-run.payload.schema.json"),
    "budget-warning.json": ("budget.warning", "company-mcp", BUDGET_WARNING_KEYS, "budget-warning.payload.schema.json"),
    "model-changed.json": ("model.changed", "company-mcp", MODEL_CHANGED_KEYS, "model-changed.payload.schema.json"),
    "skill-publish-requested.json": (
        "skill.publish_requested",
        "company-mcp",
        SKILL_PUBLISH_REQUESTED_KEYS,
        "skill-publish-requested.payload.schema.json",
    ),
    "alert-firing.json": ("alert.firing", "alertmanager", ALERT_KEYS, "alert-firing.payload.schema.json"),
    "alert-resolved.json": ("alert.resolved", "alertmanager", ALERT_KEYS, "alert-resolved.payload.schema.json"),
    "review-started.json": ("review.started", "pruefstand", REVIEW_STARTED_KEYS, "review-started.payload.schema.json"),
    "review-failed.json": ("review.failed", "pruefstand", REVIEW_FAILED_KEYS, "review-failed.payload.schema.json"),
    "review-completed.json": ("review.completed", "pruefstand", REVIEW_COMPLETED_KEYS, "review-completed.payload.schema.json"),
    "wiki-updated.json": ("wiki.updated", "company-brain", WIKI_UPDATED_KEYS, "wiki-updated.payload.schema.json"),
    "release-deployed.json": (
        "release.deployed", "github-actions", RELEASE_DEPLOYED_KEYS, "release-deployed.payload.schema.json"
    ),
    "release-rolled-back.json": (
        "release.rolled_back", "github-actions", RELEASE_ROLLED_BACK_KEYS, "release-rolled-back.payload.schema.json"
    ),
    "incident-closed.json": (
        "incident.closed", "company-mcp", INCIDENT_CLOSED_KEYS, "incident-closed.payload.schema.json"
    ),
    "idea-accepted.json": (
        "idea.accepted", "lodestar", IDEA_ACCEPTED_KEYS, "idea-accepted.payload.schema.json"
    ),
    "idea-rejected.json": (
        "idea.rejected", "lodestar", IDEA_REJECTED_KEYS, "idea-rejected.payload.schema.json"
    ),
    # Phasenwerkzeuge (Keystone bis Phoenix), jeweils <Repo>/src/<paket>/
    "design-approved.json": (
        "design.approved", "keystone", {"design_ref", "spec_ref", "adrs", "interfaces", "containers", "data_classes", "threat_model", "approvals", "source"},
        "design-approved.payload.schema.json"
    ),
    "risk-accepted.json": (
        "risk.accepted", "keystone", {"design_ref", "id", "stride", "accepted_by", "review_on"},
        "risk-accepted.payload.schema.json"
    ),
    "build-completed.json": (
        "build.completed", "foundry", {"artifact_digest", "repo", "component", "commit", "version", "slsa_level", "stages", "duration_s"},
        "build-completed.payload.schema.json"
    ),
    "test-flaky-detected.json": (
        "test.flaky_detected", "crucible", {"repo", "test", "commit", "suggested_until"},
        "test-flaky-detected.payload.schema.json"
    ),
    "security-gate-evaluated.json": (
        "security.gate_evaluated", "aegis", {"artifact_digest", "environment", "result", "policy_version", "findings", "exception_ids", "scanners"},
        "security-gate-evaluated.payload.schema.json"
    ),
    "release-blocked.json": (
        "release.blocked", "slipway", {"release_id", "environment", "failed_rules", "override_requested"},
        "release-blocked.payload.schema.json"
    ),
    "slo-budget-exhausted.json": (
        "slo.budget_exhausted", "sentinel", {"slo_id", "service", "remaining", "window", "burn_rate_1h"},
        "slo-budget-exhausted.payload.schema.json"
    ),
    "incident-opened.json": (
        "incident.opened", "phoenix", {"incident_id", "severity", "service", "environment", "started_at", "source", "suspected_deployment_id"},
        "incident-opened.payload.schema.json"
    ),
    "incident-resolved.json": (
        "incident.resolved", "phoenix", {"incident_id", "resolved_at", "mitigation"},
        "incident-resolved.payload.schema.json"
    ),
    "postmortem-published.json": (
        "postmortem.published", "phoenix", {"incident_id", "url", "lessons", "contributing_factors", "action_items"},
        "postmortem-published.payload.schema.json"
    ),
}
# Optionale Payload-Schlüssel (fehlen im Payload, wenn der Sender sie nicht setzt)
# Vertrag 2.2.0 (WS-25 T1): optionale Felder, die im Schema stehen, aber nicht in jeder Fixture vorkommen.
T1_ADDED_PROPERTIES = {
    "release-deployed.json": {"deployment_id", "policy", "flags_active", "spec_refs"},
    "release-rolled-back.json": {"trigger", "from_digest", "to_digest", "deployment_id"},
    "incident-closed.json": {"follow_up_ideas", "caused_by_deployment", "deployment_id"},
}

OPTIONAL_PAYLOAD_KEYS = {
    "wiki-updated.json": WIKI_UPDATED_OPTIONAL,
    "review-completed.json": REVIEW_COMPLETED_OPTIONAL,
    "incident-closed.json": INCIDENT_CLOSED_OPTIONAL,
    "release-deployed.json": {"service"},
    "release-rolled-back.json": {"service"},
    "incident-opened.json": {"suspected_deployment_id"},
}


def _load(path: Path):
    return json.loads(path.read_text("utf-8"))


def _payload_schema(name: str):
    return _load(PAYLOAD_DIR / FIXTURES[name][3])


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_file_exists(name):
    assert (VALID_DIR / name).is_file(), f"Fixture fehlt: {name}"


@pytest.mark.parametrize("name", FIXTURES)
def test_envelope_matches_schema(name):
    jsonschema.validate(_load(VALID_DIR / name), EVENT_SCHEMA)


@pytest.mark.parametrize("name", FIXTURES)
def test_event_type_and_source_match_sender(name):
    event_type, system, _, _ = FIXTURES[name]
    data = _load(VALID_DIR / name)
    assert data["event_type"] == event_type
    assert data["source"]["system"] == system


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_keys_match_sender(name):
    _, _, keys, _ = FIXTURES[name]
    assert set(_load(VALID_DIR / name)["payload"]) == keys


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_schema_is_marked_preliminary(name):
    assert "vorläufig" in _payload_schema(name)["$comment"]


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_schema_fields_match_sender(name):
    _, _, keys, _ = FIXTURES[name]
    schema = _payload_schema(name)
    optional = OPTIONAL_PAYLOAD_KEYS.get(name, set())
    assert set(schema["required"]) == keys - optional
    assert set(schema["properties"]) == keys | T1_ADDED_PROPERTIES.get(name, set())


@pytest.mark.parametrize("name", OPTIONAL_PAYLOAD_KEYS)
def test_optional_payload_keys_may_be_omitted(name):
    schema = _payload_schema(name)
    base = _load(VALID_DIR / name)["payload"]
    payload = {k: v for k, v in base.items() if k not in OPTIONAL_PAYLOAD_KEYS[name]}
    jsonschema.validate(payload, schema)


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_matches_preliminary_payload_schema(name):
    schema = _payload_schema(name)
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(_load(VALID_DIR / name)["payload"], schema)


@pytest.mark.parametrize("name", FIXTURES)
def test_payload_schema_rejects_each_missing_required_field(name):
    schema = _payload_schema(name)
    base = _load(VALID_DIR / name)["payload"]
    for key in schema["required"]:
        payload = {k: v for k, v in base.items() if k != key}
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(payload, schema)


def test_llm_run_envelope_and_payload_share_trace_id():
    data = _load(VALID_DIR / "llm-run.json")
    assert data["payload"]["trace_id"] == data["trace_id"]


@pytest.mark.parametrize("name", ["alert-firing.json", "alert-resolved.json"])
def test_alert_ids_follow_mapper(name):
    """event_id = nameUUIDFromBytes(fingerprint + status + startsAt), trace_id = MD5(fingerprint), occurred_at = startsAt."""
    data = _load(VALID_DIR / name)
    payload = data["payload"]
    status = data["event_type"].split(".")[1]
    assert data["trace_id"] == hashlib.md5(payload["fingerprint"].encode("utf-8")).hexdigest()
    seed = (payload["fingerprint"] + status + payload["starts_at"]).encode("utf-8")
    assert data["event_id"] == str(uuid.UUID(bytes=hashlib.md5(seed).digest(), version=3))
    assert data["occurred_at"] == payload["starts_at"]


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_uses_only_example_org_addresses(name):
    text = (VALID_DIR / name).read_text("utf-8")
    for match in EMAIL.finditer(text):
        assert match.group(1) == "example.org", f"echte Domain in {name}: {match.group(0)}"


@pytest.mark.parametrize(
    ("name", "legacy_release_id"),
    [("release-deployed.json", "v1.4.0"), ("release-rolled-back.json", "v1.4.1")],
)
def test_release_payload_schema_accepts_legacy_ids_during_migration(name, legacy_release_id):
    payload = dict(_load(VALID_DIR / name)["payload"])
    payload["release_id"] = legacy_release_id
    payload.pop("service")
    jsonschema.validate(payload, _payload_schema(name))
