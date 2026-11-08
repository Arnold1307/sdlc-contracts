import json
from pathlib import Path

import jsonschema
import pytest

from sdlc_contracts.factory_spec import FactorySpecError, parse, to_canonical_dict

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures" / "factory-spec"
VALID_DIR = FIXTURES / "valid"
INVALID_DIR = FIXTURES / "invalid"
SCHEMA = json.loads((ROOT / "schemas" / "factory-spec-v1.schema.json").read_text(encoding="utf-8"))

VALID = sorted(VALID_DIR.glob("*.md"))
INVALID = sorted(INVALID_DIR.glob("*.md"))


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def test_fixture_set_is_complete():
    assert len(VALID) == 6
    assert len(INVALID) == 12


@pytest.mark.parametrize("md", VALID, ids=lambda p: p.stem)
def test_valid_fixture_parses_to_expected(md):
    expected = json.loads(md.with_suffix(".expected.json").read_text(encoding="utf-8"))
    assert to_canonical_dict(parse(_read(md))) == expected


@pytest.mark.parametrize("md", VALID, ids=lambda p: p.stem)
def test_canonical_output_matches_schema(md):
    jsonschema.validate(to_canonical_dict(parse(_read(md))), SCHEMA)


@pytest.mark.parametrize("md", INVALID, ids=lambda p: p.stem)
def test_invalid_fixture_raises_code(md):
    with pytest.raises(FactorySpecError) as e:
        parse(_read(md))
    assert e.value.code == md.with_suffix(".error").read_text(encoding="utf-8").strip()
