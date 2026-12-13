"""Prüfung eines Nachweises nach sdlc-evidence/v1 (WS-06 A-6, AK-3).

Aufruf:
    sdlc-evidence verify <nachweis.json> [--previous <voriger-nachweis.json>]

Geprüft werden:
- HASH_MISMATCH: integrity.hash stimmt nicht mit der kanonischen Form überein
  (SHA-256 über json.dumps(doc ohne integrity.hash, sort_keys=True, separators=(",", ":"),
  ensure_ascii=False) in UTF-8; Regel aus schemas/sdlc-evidence-v1.schema.json).
- CHAIN_MISMATCH: integrity.previous_hash passt nicht zum Hash des angegebenen Vorgängers.
- STATUS_INCONSISTENT: status "complete" mit Lücken oder "with_gaps" ohne Lücken.
- INVALID_JSON, MISSING_INTEGRITY: Datei nicht lesbar bzw. ohne integrity-Block.

Exit-Code: 0 = in Ordnung, 1 = Befund, 2 = Aufruffehler.
Die Prüfung der Spec-Prüfsummen gegen SpecLab (A-6, „soweit erreichbar“) ist hier nicht enthalten.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VerifyError:
    code: str
    message: str


def canonical_hash(doc: dict) -> str:
    body = copy.deepcopy(doc)
    body.get("integrity", {}).pop("hash", None)
    canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _load(path: Path) -> tuple[dict | None, VerifyError | None]:
    try:
        doc = json.loads(Path(path).read_text("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, VerifyError("INVALID_JSON", f"{path}: {e}")
    if not isinstance(doc, dict) or not isinstance(doc.get("integrity"), dict) or "hash" not in doc["integrity"]:
        return None, VerifyError("MISSING_INTEGRITY", f"{path}: integrity.hash fehlt")
    return doc, None


def verify(path: Path, previous: Path | None = None) -> list[VerifyError]:
    doc, error = _load(path)
    if error:
        return [error]
    errors: list[VerifyError] = []

    expected = canonical_hash(doc)
    if doc["integrity"]["hash"] != expected:
        errors.append(VerifyError("HASH_MISMATCH",
                                  f"gespeichert {doc['integrity']['hash']}, berechnet {expected}"))

    gaps = doc.get("gaps") or []
    status = doc.get("status")
    if (status == "complete" and gaps) or (status == "with_gaps" and not gaps):
        errors.append(VerifyError("STATUS_INCONSISTENT", f"status={status}, Lücken={len(gaps)}"))

    if previous is not None:
        prev_doc, prev_error = _load(previous)
        if prev_error:
            errors.append(prev_error)
        elif doc["integrity"].get("previous_hash") != prev_doc["integrity"]["hash"]:
            errors.append(VerifyError("CHAIN_MISMATCH",
                                      f"previous_hash={doc['integrity'].get('previous_hash')}, "
                                      f"Vorgänger hat {prev_doc['integrity']['hash']}"))
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="sdlc-evidence", description="Nachweis sdlc-evidence/v1 prüfen")
    sub = parser.add_subparsers(dest="command")
    check = sub.add_parser("verify", help="Hash, Kette und Status eines Nachweises prüfen")
    check.add_argument("file", type=Path)
    check.add_argument("--previous", type=Path, default=None, help="voriger Release-Nachweis für die Kettenprüfung")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    if args.command != "verify":
        parser.print_usage(sys.stderr)
        return 2

    errors = verify(args.file, args.previous)
    if not errors:
        # Die CLI prüft nur Hash, Status und Kette. Das JSON-Schema prüft sie nicht (keine Laufzeitabhängigkeit).
        print(f"OK {args.file} (geprüft: Hash, Status, Kette; Schema nicht geprüft)")
        return 0
    for e in errors:
        print(f"{e.code}: {e.message}")
    return 1


def run() -> None:
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    run()
