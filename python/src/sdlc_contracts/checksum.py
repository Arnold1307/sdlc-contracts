"""Normalisierung und Prüfsumme für factory-spec/v1 (Spec A-2)."""

import hashlib

_OPEN = "---\n"
_CLOSE = "\n---\n"


def normalize(text: str) -> str:
    """Entfernt ein führendes BOM und wandelt `\\r\\n` und `\\r` in `\\n` um."""
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_frontmatter(normalized: str) -> tuple[str, str] | None:
    """Trennt einen normalisierten Text in Frontmatter-Block und Körper.

    Der Körper beginnt nach der schließenden `---`-Zeile einschließlich ihres Zeilenumbruchs.
    Gibt `None` zurück, wenn kein Frontmatter vorliegt.
    """
    if not normalized.startswith(_OPEN):
        return None
    close = normalized.find(_CLOSE, len(_OPEN) - 1)
    if close == -1:
        return None
    return normalized[len(_OPEN):close], normalized[close + len(_CLOSE):]


def digest_of_body(body: str) -> str:
    """`sha256:` + 64 Kleinbuchstaben-Hex über die UTF-8-Bytes des Körpers."""
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def body_checksum(markdown: str) -> str:
    """Prüfsumme einer vollständigen factory-spec/v1-Datei.

    Wirft `ValueError`, wenn die Datei kein Frontmatter hat.
    """
    parts = split_frontmatter(normalize(markdown))
    if parts is None:
        raise ValueError("kein Frontmatter gefunden")
    return digest_of_body(parts[1])
