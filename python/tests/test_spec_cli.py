"""CLI `sdlc-spec`: Specs ohne SpecLab-Server anlegen, freigeben und im Commit belegen."""
import json
from pathlib import Path

import pytest

from sdlc_contracts import parse
from sdlc_contracts.spec_cli import main

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def specs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path / "specs"


def _fill(path: Path) -> None:
    path.write_text(path.read_text("utf-8").replace("TODO", "Größe geklärt"), encoding="utf-8")


def _approved(specs: Path) -> Path:
    assert main(["new", "SPEC-1", "Passwort-Reset"]) == 0
    path = specs / "SPEC-1.md"
    _fill(path)
    assert main(["approve", str(path), "--by", "Petra Beispiel", "--at", "2026-12-22T10:00:00Z"]) == 0
    return path


def _entries(specs: Path) -> list[dict]:
    return json.loads((specs / "approvals.json").read_text("utf-8"))


def test_new_writes_a_parsable_draft_and_never_overwrites(specs, capsys):
    assert main(["new", "SPEC-1", "Kunde's Export"]) == 0
    spec = parse((specs / "SPEC-1.md").read_text("utf-8"))
    assert (spec.ref, spec.title, spec.version, spec.state) == ("SPEC-1", "Kunde's Export", 1, "draft")
    assert main(["new", "SPEC-1", "anders"]) == 1
    assert "existiert bereits" in capsys.readouterr().err


@pytest.mark.parametrize("ref", ["SPEC 1", "SPEC,1", "../SPEC-1", ""])
def test_new_rejects_refs_a_trailer_cannot_carry(specs, ref):
    assert main(["new", ref, "Titel"]) == 1
    assert not specs.exists()


def test_approve_refuses_open_placeholders(specs, capsys):
    main(["new", "SPEC-1", "Titel"])
    assert main(["approve", str(specs / "SPEC-1.md"), "--by", "Petra"]) == 1
    assert "TODO" in capsys.readouterr().err
    assert not (specs / "approvals.json").exists()


def test_approve_seals_the_edited_draft_and_records_the_person(specs):
    path = _approved(specs)
    assert parse(path.read_text("utf-8")).state == "approved"
    assert _entries(specs) == [
        {"ref": "SPEC-1", "version": 1, "by": "Petra Beispiel", "at": "2026-12-22T10:00:00Z"}]


def test_second_person_is_added_but_the_same_person_only_once(specs):
    path = _approved(specs)
    assert main(["approve", str(path), "--by", "Petra Beispiel"]) == 0
    assert main(["approve", str(path), "--by", "Tom Beispiel"]) == 0
    assert [e["by"] for e in _entries(specs)] == ["Petra Beispiel", "Tom Beispiel"]


def test_changed_content_loses_its_approval(specs, capsys):
    path = _approved(specs)
    path.write_text(path.read_text("utf-8").replace("Größe geklärt", "Größe geändert", 1), encoding="utf-8")
    assert main(["check"]) == 1
    assert "CHECKSUM_MISMATCH" in capsys.readouterr().out
    assert main(["approve", str(path), "--by", "Petra Beispiel"]) == 1  # not without a new version
    assert main(["seal", str(path)]) == 0
    spec = parse(path.read_text("utf-8"))
    assert (spec.version, spec.state) == (2, "draft")


def test_seal_leaves_an_unchanged_approved_spec_alone(specs):
    path = _approved(specs)
    before = path.read_bytes()
    assert main(["seal", str(path)]) == 0
    assert path.read_bytes() == before


def test_seal_keeps_windows_line_endings(specs):
    main(["new", "SPEC-1", "Titel"])
    path = specs / "SPEC-1.md"
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"TODO", b"klar").replace(b"\n", b"\r\n"))
    assert main(["seal", str(path)]) == 0
    raw = path.read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n")
    parse(raw.decode("utf-8"))


def test_check_accepts_approved_specs_and_ignores_other_markdown(specs, capsys):
    _approved(specs)
    (specs / "README.md").write_text("# Notizen\n", encoding="utf-8")
    assert main(["check"]) == 0
    assert "1 Spec" in capsys.readouterr().out


def test_check_reports_state_approved_without_a_recorded_person(specs, capsys):
    _approved(specs)
    (specs / "approvals.json").unlink()
    assert main(["check"]) == 1
    assert "NO_APPROVAL_RECORD" in capsys.readouterr().out


def test_check_reports_duplicate_refs(specs, capsys):
    path = _approved(specs)
    (specs / "kopie.md").write_bytes(path.read_bytes())
    assert main(["check"]) == 1
    assert "DUPLICATE_REF" in capsys.readouterr().out


def test_check_without_any_spec_is_not_a_silent_pass(specs, capsys):
    specs.mkdir()
    assert main(["check"]) == 1
    assert "keine Spec" in capsys.readouterr().err


def test_broken_approvals_file_is_reported_and_kept(specs, capsys):
    path = _approved(specs)
    (specs / "approvals.json").write_text("{kaputt", encoding="utf-8")
    assert main(["approve", str(path), "--by", "Tom"]) == 1
    assert "approvals.json" in capsys.readouterr().err
    assert (specs / "approvals.json").read_text("utf-8") == "{kaputt"


@pytest.mark.parametrize("message, code", [
    ("feat: Reset\n\nSpec-Ref: SPEC-1\n", 0),
    ("feat: Reset\n\nspec-ref: SPEC-1\n", 0),
    ("feat: Reset\n", 1),
    ("feat: Reset\n\nSpec-Ref: SPEC-9\n", 1),
    ("feat: Reset\n\nSpec-Ref: SPEC-1, SPEC-9\n", 1),
    ("feat: Reset\n\n# Spec-Ref: SPEC-1\n", 1),
    ("feat: Reset\n\n# ------------------------ >8 ------------------------\nSpec-Ref: SPEC-1\n", 1),
    ("Merge branch 'main'\n", 0),
    ("fixup! feat: Reset\n", 0),
])
def test_commit_msg_hook(specs, tmp_path, message, code):
    _approved(specs)
    file = tmp_path / "COMMIT_EDITMSG"
    file.write_text(message, encoding="utf-8")
    assert main(["commit-msg", str(file)]) == code
    assert main(["commit-msg", str(file), "--warn"]) == 0


def test_commit_msg_rejects_a_draft(specs, tmp_path, capsys):
    main(["new", "SPEC-1", "Titel"])
    file = tmp_path / "COMMIT_EDITMSG"
    file.write_text("feat: x\n\nSpec-Ref: SPEC-1\n", encoding="utf-8")
    assert main(["commit-msg", str(file)]) == 1
    assert "nicht freigegeben" in capsys.readouterr().err


def test_usage_error_is_distinguishable_from_a_finding():
    assert main([]) == 2
    assert main(["unbekannt"]) == 2
