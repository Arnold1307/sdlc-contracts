"""Konformität mit docs/trailer-v1.md: Referenzauswertung der Trailer und der Testbelege.

Die Auswertung hier ist die Referenz für die Regeln in Abschnitt 2 bis 4. Werkzeuge, die Trailer lesen,
müssen dieselben Fälle gleich auswerten. Das Paket sdlc_contracts bekommt dafür keine neue API.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VALID_DIR = ROOT / "fixtures" / "trailers" / "valid"
INVALID_DIR = ROOT / "fixtures" / "trailers" / "invalid"

TRAILER = re.compile(r"^(?P<key>[A-Za-z-]+):[ \t]*(?P<value>.*?)[ \t]*$")
KEYS = {"spec-ref", "task-ref", "assisted-by", "approved-by", "reviewed-by", "co-authored-by"}
PLACEHOLDERS = {"none", "n/a", "-", "tbd", "unknown"}
REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
ASSISTED_BY = re.compile(r"^([^\s()]+)(?:\s*\(([^()\s]+)\))?$")
KNOWN_AI = re.compile(r"(claude|anthropic|copilot|cursor|codex|gemini|aider|devin|chatgpt|actor)", re.IGNORECASE)
QUALIFIED = re.compile(r"(?<![\w.-])([A-Za-z0-9][A-Za-z0-9._-]*)#((?:AK|FR)-\d+)(?![\w-])")


@dataclass
class Reading:
    spec_refs: list = field(default_factory=list)
    task_ref: str | None = None
    ai: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def read_trailers(message: str) -> Reading:
    """Liest nur den letzten Absatz; Trailer im Fließtext davor zählen nicht (Abschnitt 8)."""
    last = message.replace("\r\n", "\n").rstrip("\n").rsplit("\n\n", 1)[-1]
    out, tasks = Reading(), []
    for line in last.split("\n"):
        match = TRAILER.match(line)
        if not match or match["key"].lower() not in KEYS:
            continue
        key, value = match["key"].lower(), match["value"]
        if key == "spec-ref":
            if not value:
                out.errors.append("EMPTY_VALUE")
            for part in filter(None, (p.strip() for p in value.split(","))):
                if part.lower() in PLACEHOLDERS:
                    out.errors.append("PLACEHOLDER")
                elif not REF.match(part):
                    out.errors.append("INVALID_REF")
                elif part not in out.spec_refs:
                    out.spec_refs.append(part)
        elif key == "task-ref":
            if not value:
                out.errors.append("EMPTY_VALUE")
            elif not REF.match(value):
                out.errors.append("INVALID_REF")
            else:
                tasks.append(value)
        elif key == "assisted-by":
            found = ASSISTED_BY.match(value)
            if not found:
                out.errors.append("INVALID_VALUE")
            elif {"tool": found[1], "model": found[2]} not in out.ai:
                out.ai.append({"tool": found[1], "model": found[2]})
        elif key == "co-authored-by":
            known = KNOWN_AI.search(value)
            if known and {"tool": known[1], "model": None} not in out.ai:
                out.ai.append({"tool": known[1], "model": None})
    if len(set(tasks)) > 1:
        out.errors.append("MULTIPLE_TASK_REF")
    out.task_ref = tasks[0] if tasks else None
    out.errors = list(dict.fromkeys(out.errors))
    return out


def covers(text: str, ref: str, criterion: str) -> bool:
    """Belegt der Testtext das Kriterium? Nur die volle, exakt geschriebene Referenz zählt (Abschnitt 3)."""
    return any(r == ref and c == criterion for r, c in QUALIFIED.findall(text))


def _cases(directory: Path, suffix: str):
    return sorted(directory.glob(f"*{suffix}"))


VALID = _cases(VALID_DIR, ".txt")
INVALID = _cases(INVALID_DIR, ".txt")


def test_every_case_has_its_expectation():
    for path in VALID:
        assert path.with_name(path.stem + ".expected.json").is_file(), path.name
    for path in INVALID:
        assert path.with_name(path.stem + ".error").is_file(), path.name
    assert VALID and INVALID


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_valid_message_is_read_as_expected(path):
    expected = json.loads(path.with_name(path.stem + ".expected.json").read_text(encoding="utf-8"))
    reading = read_trailers(path.read_text(encoding="utf-8"))
    assert reading.errors == []
    assert reading.spec_refs == expected["spec_refs"]
    assert reading.task_ref == expected["task_ref"]
    assert reading.ai == expected["ai"]


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.stem)
def test_invalid_message_is_rejected_with_its_code(path):
    code = path.with_name(path.stem + ".error").read_text(encoding="utf-8").strip()
    assert code in read_trailers(path.read_text(encoding="utf-8")).errors


def test_trailer_in_the_body_is_not_a_reference():
    reading = read_trailers("fix: x\n\nSpec-Ref: SPEC-9\n\nohne Trailer")
    assert reading.spec_refs == []


@pytest.mark.parametrize("text, ref, criterion, expected", [
    ("def test_login():  # SPEC-21#AK-1", "SPEC-21", "AK-1", True),
    ("# AK-1 steht allein da", "SPEC-21", "AK-1", False),
    ("# spec-21#AK-1 mit falscher Schreibweise", "SPEC-21", "AK-1", False),
    ("# SPEC-21#AK-10 ist ein anderes Kriterium", "SPEC-21", "AK-1", False),
    ("# SPEC-21#AK_1 mit Unterstrich", "SPEC-21", "AK-1", False),
    ("# 001-login#FR-001", "001-login", "FR-001", True),
])
def test_test_marker_needs_the_full_reference(text, ref, criterion, expected):
    assert covers(text, ref, criterion) is expected
