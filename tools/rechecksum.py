"""Setzt die Zeile `checksum:` einer factory-spec/v1-Datei neu (nur zum Erstellen von Fixtures).

Aufruf: python tools/rechecksum.py <datei.md> [...]

Regel (Spec A-2): sha256 über den UTF-8-Körper nach der schließenden `---`-Zeile,
nachdem `\\r\\n` und `\\r` zu `\\n` normalisiert wurden. Zeilenenden der Datei bleiben erhalten.
"""

import hashlib
import re
import sys
from pathlib import Path

CHECKSUM_LINE = re.compile(r"^(sha256|checksum): .*$", re.MULTILINE)


def body_checksum(markdown: str) -> str:
    normalized = markdown.replace("\r\n", "\n").replace("\r", "\n")
    if normalized.startswith("﻿"):
        normalized = normalized[1:]
    close = normalized.index("\n---\n", 4) + 1  # Beginn der schließenden ---Zeile
    body = normalized[close + len("---\n"):]
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def rechecksum(path: Path) -> str:
    raw = path.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    digest = body_checksum(normalized)
    front_end = normalized.index("\n---\n", 4) + 1  # Position der schließenden ---Zeile
    front, rest = normalized[:front_end], normalized[front_end:]
    if CHECKSUM_LINE.search(front):
        front = CHECKSUM_LINE.sub(f"checksum: {digest}", front, count=1)
    else:
        front = front + f"checksum: {digest}\n"
    updated = front + rest
    path.write_bytes(updated.replace("\n", eol).encode("utf-8"))
    return digest


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Aufruf: python tools/rechecksum.py <datei.md> [...]")
    for arg in sys.argv[1:]:
        print(f"{arg}: {rechecksum(Path(arg))}")
