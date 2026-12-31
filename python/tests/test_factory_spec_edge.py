import hashlib
from pathlib import Path

import pytest

from sdlc_contracts.checksum import body_checksum
from sdlc_contracts.factory_spec import FactorySpecError, parse

VALID_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "factory-spec" / "valid"


def _valid(name: str) -> str:
    return (VALID_DIR / name).read_text(encoding="utf-8")


def test_too_large():
    with pytest.raises(FactorySpecError) as e:
        parse("x" * 200_001)
    assert e.value.code == "TOO_LARGE"


def test_size_limit_counts_utf8_bytes():
    # 100 001 Zeichen, aber 200 002 Byte in UTF-8
    with pytest.raises(FactorySpecError) as e:
        parse("ä" * 100_001)
    assert e.value.code == "TOO_LARGE"


def test_exactly_200_000_bytes_is_not_too_large():
    with pytest.raises(FactorySpecError) as e:
        parse("x" * 200_000)
    assert e.value.code == "MISSING_FRONTMATTER"


def test_bom_is_ignored():
    text = _valid("speclab-export-minimal.md")
    assert parse("﻿" + text) == parse(text)


def test_require_approved_rejects_draft():
    with pytest.raises(FactorySpecError) as e:
        parse(_valid("draft-state.md")).require_approved()
    assert e.value.code == "NOT_APPROVED"


def test_require_approved_returns_approved_spec():
    spec = parse(_valid("speclab-export-minimal.md"))
    assert spec.require_approved() is spec


def test_crlf_and_cr_hash_like_lf():
    lf = _valid("speclab-export-minimal.md").replace("\r\n", "\n")
    assert body_checksum(lf.replace("\n", "\r\n")) == body_checksum(lf)
    assert body_checksum(lf.replace("\n", "\r")) == body_checksum(lf)


# --- Parser-Entscheidungen (docs/factory-spec-v1.md, Abschnitt 9) ---

_HEADER = "format: factory-spec/v1\nref: 'SPEC-1'\ntitle: 'T'\nversion: 1\nstate: approved\n"
_GOAL = "## Ziel\n\nZiel.\n"
_CRIT = "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** g\n- **Wenn** w\n- **Dann** d\n"


def _doc(body: str, header: str = _HEADER, checksum: str | None = None) -> str:
    if checksum is None:
        checksum = "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()
    return f"---\n{header}checksum: {checksum}\n---\n{body}"


def test_empty_checksum_counts_as_missing():
    text = _doc(_GOAL + _CRIT, checksum="")
    with pytest.raises(FactorySpecError) as e:
        parse(text)
    assert e.value.code == "MISSING_CHECKSUM"


def test_empty_background_section_is_empty_string():
    assert parse(_doc(_GOAL + _CRIT + "\n## Hintergrund\n\n")).background == ""


def test_missing_background_section_is_none():
    assert parse(_doc(_GOAL + _CRIT)).background is None


def test_duplicate_frontmatter_key_first_wins():
    header = _HEADER + "ref: 'ZWEIT'\n"
    assert parse(_doc(_GOAL + _CRIT, header=header)).ref == "SPEC-1"


def test_duplicate_section_first_wins():
    body = "## Ziel\n\nErstes\n\n## Ziel\n\nZweites\n\n" + _CRIT
    assert parse(_doc(body)).goal == "Erstes"


def test_duplicate_gegeben_line_first_wins():
    body = _GOAL + "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** erst\n- **Gegeben** zweit\n- **Wenn** w\n- **Dann** d\n"
    assert parse(_doc(body)).acceptance_criteria[0].given == "erst"


@pytest.mark.parametrize(("value", "critical"), [("ja", True), ("Ja", False), ("JA", False), ("yes", False)])
def test_kritisch_only_exact_ja(value, critical):
    body = _GOAL + _CRIT.replace("- **Dann** d\n", f"- **Dann** d\n- **Kritisch** {value}\n")
    assert parse(_doc(body)).acceptance_criteria[0].critical is critical


def test_duplicate_id_is_checked_before_incomplete():
    body = _GOAL + "## Akzeptanzkriterien\n\n### AK-1\n\n- **Gegeben** g\n\n### AK-1\n\n- **Gegeben** g\n- **Wenn** w\n- **Dann** d\n"
    with pytest.raises(FactorySpecError) as e:
        parse(_doc(body))
    assert e.value.code == "DUPLICATE_CRITERION"


# --- Versionsgrenze (docs/factory-spec-v1.md, Abschnitt 9.6): Ganzzahl 1 bis 2147483647 ---


def _with_version(version: str) -> str:
    return _doc(_GOAL + _CRIT, header=_HEADER.replace("version: 1\n", f"version: {version}\n"))


def test_version_int_max_is_accepted():
    assert parse(_with_version("2147483647")).version == 2147483647


def test_version_above_int_max_is_missing_field():
    with pytest.raises(FactorySpecError) as e:
        parse(_with_version("2147483648"))
    assert e.value.code == "MISSING_FIELD"


def test_version_zero_is_missing_field():
    with pytest.raises(FactorySpecError) as e:
        parse(_with_version("0"))
    assert e.value.code == "MISSING_FIELD"


def test_missing_design_section_is_none_and_omitted_from_canonical():
    spec = parse(_doc(_GOAL + _CRIT))
    assert spec.design is None
    from sdlc_contracts.factory_spec import to_canonical_dict
    assert "design" not in to_canonical_dict(spec)


def test_empty_design_section_produces_empty_lists():
    spec = parse(_doc(_GOAL + _CRIT + "\n## Design\n\n"))
    assert spec.design is not None
    assert spec.design.adrs == ()
    assert spec.design.interfaces == ()
    assert spec.design.risks == ()
