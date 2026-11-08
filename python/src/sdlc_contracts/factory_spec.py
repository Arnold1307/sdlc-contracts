"""Parser für factory-spec/v1 (Markdown mit Frontmatter). Prüfreihenfolge: docs/factory-spec-v1.md, Abschnitt 3."""

import re
from dataclasses import dataclass

from sdlc_contracts.checksum import digest_of_body, normalize, split_frontmatter

FORMAT = "factory-spec/v1"
MAX_BYTES = 200_000
MAX_VERSION = 2_147_483_647  # Integer.MAX_VALUE; Entscheidung in docs/factory-spec-v1.md, Abschnitt 9.6

_CHECKSUM_RE = re.compile(r"sha256:[0-9a-f]{64}")
_VERSION_RE = re.compile(r"[0-9]+")
_AK_HEADING_RE = re.compile(r"### AK-[0-9]+")
_FIELD_RE = re.compile(r"- \*\*(Gegeben|Wenn|Dann|Kritisch)\*\*\s*(.*)")


class FactorySpecError(ValueError):
    """Fehler beim Parsen. `code` ist einer der festen Fehlercodes aus der Spec."""

    def __init__(self, code: str, message: str = ""):
        self.code = code
        super().__init__(f"{code}: {message}" if message else code)


@dataclass(frozen=True)
class AcceptanceCriterion:
    id: str
    given: str
    when: str
    then: str
    critical: bool


@dataclass(frozen=True)
class FactorySpec:
    format: str
    ref: str
    title: str
    version: int
    state: str
    checksum: str
    goal: str
    non_goals: tuple[str, ...]
    acceptance_criteria: tuple[AcceptanceCriterion, ...]
    background: str | None

    def require_approved(self) -> "FactorySpec":
        if self.state != "approved":
            raise FactorySpecError("NOT_APPROVED", f"Spec {self.ref} hat den Status {self.state}")
        return self


def parse(text: str) -> FactorySpec:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise FactorySpecError("TOO_LARGE", f"mehr als {MAX_BYTES} Byte")

    normalized = normalize(text)
    parts = split_frontmatter(normalized)
    if parts is None:
        raise FactorySpecError("MISSING_FRONTMATTER")
    block, body = parts

    fields = _frontmatter_fields(block)

    fmt = fields.get("format", "")
    if not fmt:
        raise FactorySpecError("MISSING_FIELD", "format")
    if fmt != FORMAT:
        raise FactorySpecError("UNSUPPORTED_FORMAT", fmt)

    for key in ("ref", "title"):
        if not fields.get(key):
            raise FactorySpecError("MISSING_FIELD", key)
    version = fields.get("version", "")
    if not _VERSION_RE.fullmatch(version) or not 1 <= int(version) <= MAX_VERSION:
        raise FactorySpecError("MISSING_FIELD", "version")
    state = fields.get("state", "")
    if state not in ("draft", "approved"):
        raise FactorySpecError("MISSING_FIELD", "state")

    checksum = fields.get("checksum", "")
    if not checksum:
        raise FactorySpecError("MISSING_CHECKSUM")
    if not _CHECKSUM_RE.fullmatch(checksum):
        raise FactorySpecError("MALFORMED_CHECKSUM")
    if digest_of_body(body) != checksum:
        raise FactorySpecError("CHECKSUM_MISMATCH")

    sections = _sections(body)

    goal = _section_text(sections, "Ziel")
    if not goal:
        raise FactorySpecError("MISSING_GOAL")

    criteria = _criteria(sections.get("Akzeptanzkriterien", []))

    non_goals = tuple(
        item
        for item in (
            line.strip()[2:].strip()
            for line in sections.get("Nicht-Ziele", [])
            if line.strip().startswith("- ")
        )
        if item
    )

    background = _section_text(sections, "Hintergrund") if "Hintergrund" in sections else None

    return FactorySpec(
        format=fmt,
        ref=fields["ref"],
        title=fields["title"],
        version=int(version),
        state=state,
        checksum=checksum,
        goal=goal,
        non_goals=non_goals,
        acceptance_criteria=criteria,
        background=background,
    )


def to_canonical_dict(spec: FactorySpec) -> dict:
    """Kanonisches Modell wie in `schemas/factory-spec-v1.schema.json`."""
    return {
        "format": spec.format,
        "ref": spec.ref,
        "title": spec.title,
        "version": spec.version,
        "state": spec.state,
        "checksum": spec.checksum,
        "goal": spec.goal,
        "non_goals": list(spec.non_goals),
        "acceptance_criteria": [
            {
                "id": c.id,
                "given": c.given,
                "when": c.when,
                "then": c.then,
                "critical": c.critical,
            }
            for c in spec.acceptance_criteria
        ],
        "background": spec.background,
    }


def _frontmatter_fields(block: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in block.split("\n"):
        key, sep, raw = line.partition(":")
        key = key.strip()
        if not sep or not key or key in fields:
            continue
        fields[key] = _scalar(raw.strip())
    return fields


def _scalar(raw: str) -> str:
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def _sections(body: str) -> dict[str, list[str]]:
    """Abschnitte nach `## `-Überschrift; bei Dubletten gewinnt der erste (Spec 9.3)."""
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in body.split("\n"):
        if line.startswith("## "):
            name = line[3:].strip()
            if name in sections:
                current = None  # Dublette: ihr Inhalt wird verworfen
            else:
                current = sections[name] = []
        elif current is not None:
            current.append(line)
    return sections


def _section_text(sections: dict[str, list[str]], name: str) -> str | None:
    lines = sections.get(name)
    if lines is None:
        return None
    return "\n".join(lines).strip()


def _criteria(lines: list[str]) -> tuple[AcceptanceCriterion, ...]:
    blocks: list[tuple[str, dict[str, str]]] = []
    current: dict[str, str] | None = None
    for line in lines:
        stripped = line.strip()
        if _AK_HEADING_RE.fullmatch(stripped):
            current = {}
            blocks.append((stripped[4:], current))
            continue
        if current is None:
            continue
        match = _FIELD_RE.fullmatch(stripped)
        if match and match.group(1) not in current:
            current[match.group(1)] = match.group(2).strip()

    if not blocks:
        raise FactorySpecError("MISSING_CRITERIA")

    seen: set[str] = set()
    for criterion_id, _ in blocks:
        if criterion_id in seen:
            raise FactorySpecError("DUPLICATE_CRITERION", criterion_id)
        seen.add(criterion_id)

    result = []
    for criterion_id, fields in blocks:
        if not all(fields.get(key) for key in ("Gegeben", "Wenn", "Dann")):
            raise FactorySpecError("INCOMPLETE_CRITERION", criterion_id)
        result.append(
            AcceptanceCriterion(
                id=criterion_id,
                given=fields["Gegeben"],
                when=fields["Wenn"],
                then=fields["Dann"],
                critical=fields.get("Kritisch") == "ja",
            )
        )
    return tuple(result)
