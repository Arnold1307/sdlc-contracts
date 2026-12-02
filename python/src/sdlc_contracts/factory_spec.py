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
_TP_HEADING_RE = re.compile(r"### TP-[0-9]+")
_AK_ID_RE = re.compile(r"AK-[0-9]+")
_TP_ID_RE = re.compile(r"TP-[0-9]+")
_ADR_ID_RE = re.compile(r"\bADR-[0-9]+\b")
_SEPARATOR_CELL_RE = re.compile(r":?-{2,}:?")
_FIELD_RE = re.compile(r"- \*\*(Gegeben|Wenn|Dann|Kritisch)\*\*\s*(.*)")
_TP_FIELD_RE = re.compile(
    r"- \*\*(Titel|Requirement|Aktion|Szenarien|Blockiert durch|Ticket)\*\*\s*(.*)"
)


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
class TicketPlanItem:
    id: str
    title: str
    requirement: str
    action: str
    scenarios: tuple[str, ...]
    blocked_by: tuple[str, ...]
    ticket: str


@dataclass(frozen=True)
class DesignRisk:
    threat: str
    impact: str
    mitigation: str
    owner: str


@dataclass(frozen=True)
class DesignSection:
    adrs: tuple[str, ...]
    interfaces: tuple[str, ...]
    risks: tuple[DesignRisk, ...]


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
    ticket_plan: tuple[TicketPlanItem, ...]
    design: DesignSection | None = None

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

    criterion_ids = {c.id for c in criteria}
    ticket_plan = _ticket_plan(sections.get("Ticket-Plan", []), criterion_ids)
    design = _design_section(sections["Design"]) if "Design" in sections else None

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
        ticket_plan=ticket_plan,
        design=design,
    )


def to_canonical_dict(spec: FactorySpec) -> dict:
    """Kanonisches Modell wie in `schemas/factory-spec-v1.schema.json`."""
    out = {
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
        "ticket_plan": [
            {
                "id": item.id,
                "title": item.title,
                "requirement": item.requirement,
                "action": item.action,
                "scenarios": list(item.scenarios),
                "blocked_by": list(item.blocked_by),
                "ticket": item.ticket,
            }
            for item in spec.ticket_plan
        ],
    }
    if spec.design is not None:
        out["design"] = {
            "adrs": list(spec.design.adrs),
            "interfaces": list(spec.design.interfaces),
            "risks": [
                {
                    "threat": risk.threat,
                    "impact": risk.impact,
                    "mitigation": risk.mitigation,
                    "owner": risk.owner,
                }
                for risk in spec.design.risks
            ],
        }
    return out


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


def _ticket_plan(lines: list[str], criterion_ids: set[str]) -> tuple[TicketPlanItem, ...]:
    blocks: list[tuple[str, dict[str, str]]] = []
    current: dict[str, str] | None = None
    for line in lines:
        stripped = line.strip()
        if _TP_HEADING_RE.fullmatch(stripped):
            current = {}
            blocks.append((stripped[4:], current))
            continue
        if current is None:
            continue
        match = _TP_FIELD_RE.fullmatch(stripped)
        if match and match.group(1) not in current:
            current[match.group(1)] = match.group(2).strip()

    if not blocks:
        return ()

    seen: set[str] = set()
    for plan_id, _ in blocks:
        if plan_id in seen:
            raise FactorySpecError("TICKET_PLAN_INVALID", plan_id)
        seen.add(plan_id)

    blocked_by_by_id: dict[str, tuple[str, ...]] = {}
    result: list[TicketPlanItem] = []
    for plan_id, fields in blocks:
        title = fields.get("Titel")
        requirement = fields.get("Requirement")
        action = fields.get("Aktion")
        if not title or not requirement or not action:
            raise FactorySpecError("TICKET_PLAN_INVALID", plan_id)
        if action not in ("create", "link"):
            raise FactorySpecError("TICKET_PLAN_INVALID", plan_id)

        scenarios = _split_ids(fields.get("Szenarien"))
        for scenario in scenarios:
            if not _AK_ID_RE.fullmatch(scenario) or scenario not in criterion_ids:
                raise FactorySpecError("TICKET_PLAN_INVALID", scenario)

        blocked_by = _split_ids(fields.get("Blockiert durch"))
        for blocker in blocked_by:
            if (
                not _TP_ID_RE.fullmatch(blocker)
                or blocker == plan_id
                or blocker not in seen
            ):
                raise FactorySpecError("TICKET_PLAN_INVALID", blocker)
        blocked_by_by_id[plan_id] = blocked_by

        result.append(
            TicketPlanItem(
                id=plan_id,
                title=title,
                requirement=requirement,
                action=action,
                scenarios=scenarios,
                blocked_by=blocked_by,
                ticket=fields.get("Ticket") or "",
            )
        )

    _detect_cycles(blocked_by_by_id)
    return tuple(result)


def _split_ids(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ()
    return tuple(part for part in (p.strip() for p in raw.split(",")) if part)


def _detect_cycles(blocked_by_by_id: dict[str, tuple[str, ...]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def cycle_from(plan_id: str) -> bool:
        if plan_id in visited:
            return False
        if plan_id in visiting:
            return True
        visiting.add(plan_id)
        for blocker in blocked_by_by_id.get(plan_id, ()):
            if cycle_from(blocker):
                return True
        visiting.remove(plan_id)
        visited.add(plan_id)
        return False

    for plan_id in blocked_by_by_id:
        if cycle_from(plan_id):
            raise FactorySpecError("TICKET_PLAN_INVALID", plan_id)


def _design_section(lines: list[str]) -> DesignSection:
    adrs: list[str] = []
    seen_adrs: set[str] = set()
    interfaces: list[str] = []
    risks: list[DesignRisk] = []
    sub: str | None = None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("### "):
            sub = stripped[4:].strip()
            continue
        if sub is None or not stripped:
            continue
        if sub == "ADRs":
            if stripped.startswith("- "):
                for match in _ADR_ID_RE.findall(stripped):
                    if match not in seen_adrs:
                        seen_adrs.add(match)
                        adrs.append(match)
        elif sub == "Schnittstellen":
            if stripped.startswith("- "):
                item = stripped[2:].strip()
                if item:
                    interfaces.append(item)
        elif sub == "Risiken" and stripped.startswith("|"):
            cells = _parse_table_cells(stripped)
            if len(cells) >= 4 and not _is_separator_row(cells) and not _is_risk_header(cells):
                threat, impact, mitigation, owner = cells[0], cells[1], cells[2], cells[3]
                if threat and impact and mitigation and owner:
                    risks.append(DesignRisk(threat=threat, impact=impact, mitigation=mitigation, owner=owner))
    return DesignSection(adrs=tuple(adrs), interfaces=tuple(interfaces), risks=tuple(risks))


def _parse_table_cells(line: str) -> list[str]:
    inner = line[1:] if line.startswith("|") else line
    if inner.endswith("|"):
        inner = inner[:-1]
    return [part.strip() for part in inner.split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return all(not cell or bool(_SEPARATOR_CELL_RE.fullmatch(cell)) for cell in cells)


def _is_risk_header(cells: list[str]) -> bool:
    return cells[0].lower() in ("bedrohung", "threat")
