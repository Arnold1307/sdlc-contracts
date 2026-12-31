"""Synchronize or check the versioned Lodestar/SpecLab event-contract snapshots."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CONTRACT_FILES = {
    Path("schemas/sdlc-event-v1.schema.json"): Path("schemas/sdlc-event-v1.schema.json"),
    Path("schemas/payloads/idea-accepted.payload.schema.json"): Path("schemas/idea-accepted.payload.schema.json"),
    Path("schemas/payloads/idea-rejected.payload.schema.json"): Path("schemas/idea-rejected.payload.schema.json"),
    Path("fixtures/events/valid/idea-accepted.json"): Path("fixtures/idea-accepted.json"),
    Path("fixtures/events/valid/idea-rejected.json"): Path("fixtures/idea-rejected.json"),
}
CONSUMERS = ("Lodestar", "SpecLab")
PIN = re.compile(r"commit `([0-9a-f]{40})`")


def synchronize(workspace: Path, source_commit: str | None, write: bool) -> list[str]:
    contracts_root = workspace / "sdlc-contracts"
    findings: list[str] = []
    if source_commit is not None and not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        return ["source commit must be a full lowercase 40-character Git SHA"]
    if write and source_commit is None:
        return ["--write requires --source-commit with the commit containing the canonical contracts"]

    for consumer in CONSUMERS:
        snapshot_root = workspace / consumer / "contracts" / "lodestar"
        readme = snapshot_root / "README.md"
        if not snapshot_root.is_dir() or not readme.is_file():
            findings.append(f"{consumer}: snapshot directory or README is missing")
            continue
        for source_rel, target_rel in CONTRACT_FILES.items():
            source = contracts_root / source_rel
            target = snapshot_root / target_rel
            if not source.is_file():
                findings.append(f"canonical contract is missing: {source_rel.as_posix()}")
                continue
            if write:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            elif not target.is_file() or target.read_bytes() != source.read_bytes():
                findings.append(f"{consumer}: snapshot differs: {target_rel.as_posix()}")

        text = readme.read_text(encoding="utf-8")
        match = PIN.search(text)
        if write and source_commit is not None:
            if not match:
                findings.append(f"{consumer}: README has no source commit pin")
            else:
                readme.write_text(
                    text[:match.start(1)] + source_commit + text[match.end(1):],
                    encoding="utf-8",
                    newline="\n",
                )
        elif source_commit is not None and (not match or match.group(1) != source_commit):
            findings.append(f"{consumer}: README source pin does not match {source_commit}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="report snapshot drift without changing files")
    mode.add_argument("--write", action="store_true", help="copy canonical files into both consumer snapshots")
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--source-commit", help="full Git SHA containing the canonical contract files")
    args = parser.parse_args(argv)

    findings = synchronize(args.workspace.resolve(), args.source_commit, args.write)
    if findings:
        for finding in findings:
            print(finding, file=sys.stderr)
        return 1
    print("Lodestar- und SpecLab-Event-Snapshots sind synchron." if args.check else
          "Lodestar- und SpecLab-Event-Snapshots wurden aktualisiert.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
