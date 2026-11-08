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
