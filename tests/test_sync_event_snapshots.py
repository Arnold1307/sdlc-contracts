import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "sync_event_snapshots.py"
SPEC = importlib.util.spec_from_file_location("sync_event_snapshots", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _workspace(tmp_path: Path) -> Path:
    source = tmp_path / "sdlc-contracts"
    for source_rel, _ in MODULE.CONTRACT_FILES.items():
        path = source / source_rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"canonical:{source_rel.name}", encoding="utf-8")
    for consumer in MODULE.CONSUMERS:
        root = tmp_path / consumer / "contracts" / "lodestar"
        root.mkdir(parents=True)
        (root / "README.md").write_text(
            "Source commit `0000000000000000000000000000000000000000`.\n",
            encoding="utf-8",
        )
    return tmp_path


def test_write_updates_both_snapshots_and_pins(tmp_path):
    workspace = _workspace(tmp_path)
    commit = "1" * 40

    assert MODULE.synchronize(workspace, commit, write=True) == []
    assert MODULE.synchronize(workspace, commit, write=False) == []
    for consumer in MODULE.CONSUMERS:
        root = workspace / consumer / "contracts" / "lodestar"
        assert commit in (root / "README.md").read_text(encoding="utf-8")
        for source_rel, target_rel in MODULE.CONTRACT_FILES.items():
            assert (root / target_rel).read_bytes() == (
                workspace / "sdlc-contracts" / source_rel
            ).read_bytes()


def test_check_reports_snapshot_drift(tmp_path):
    workspace = _workspace(tmp_path)
    findings = MODULE.synchronize(workspace, None, write=False)
    assert any("Lodestar: snapshot differs" in finding for finding in findings)


def test_write_requires_a_full_source_commit(tmp_path):
    findings = MODULE.synchronize(_workspace(tmp_path), None, write=True)
    assert findings == [
        "--write requires --source-commit with the commit containing the canonical contracts"
    ]
