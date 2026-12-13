"""WS-06 T8: CLI `sdlc-evidence verify` (Spec A-6, AK-3)."""
import json
from pathlib import Path

import pytest

from sdlc_contracts.evidence_cli import main, verify

ROOT = Path(__file__).resolve().parents[2]
VALID = ROOT / "fixtures" / "evidence" / "valid"


def _copy(tmp_path, name, mutate=None):
    doc = json.loads((VALID / name).read_text("utf-8"))
    if mutate:
        mutate(doc)
    target = tmp_path / name
    target.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return target


def test_valid_fixture_verifies(capsys):
    assert verify(VALID / "complete.json") == []
    assert main(["verify", str(VALID / "complete.json")]) == 0
    out = capsys.readouterr().out
    assert out.startswith("OK ")
    assert "Schema nicht geprüft" in out


def test_tampered_field_reports_hash_mismatch_with_non_zero_exit(tmp_path, capsys):
    # AK-3: Feld nachträglich geändert
    path = _copy(tmp_path, "complete.json",
                 lambda d: d["changes"][0]["review_report"]["findings"].update(high=0))
    assert [e.code for e in verify(path)] == ["HASH_MISMATCH"]
    assert main(["verify", str(path)]) != 0
    assert "HASH_MISMATCH" in capsys.readouterr().out


def test_chain_to_previous_release_is_checked():
    assert verify(VALID / "with-gaps.json", previous=VALID / "complete.json") == []


def test_wrong_previous_release_reports_chain_mismatch():
    codes = [e.code for e in verify(VALID / "complete.json", previous=VALID / "with-gaps.json")]
    assert codes == ["CHAIN_MISMATCH"]


def test_status_complete_with_gaps_is_reported(tmp_path):
    path = _copy(tmp_path, "with-gaps.json", lambda d: d.update(status="complete"))
    codes = [e.code for e in verify(path)]
    assert "STATUS_INCONSISTENT" in codes


@pytest.mark.parametrize("content, code", [
    ("{kein json", "INVALID_JSON"),
    ('{"schema_version": "sdlc-evidence/v1"}', "MISSING_INTEGRITY"),
])
def test_unreadable_documents_report_a_code(tmp_path, content, code):
    path = tmp_path / "x.json"
    path.write_text(content, encoding="utf-8")
    assert [e.code for e in verify(path)] == [code]


def test_usage_error_exits_with_2(capsys):
    assert main([]) == 2
