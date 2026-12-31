import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "factory-spec-v1.schema.json"
VALID_DIR = ROOT / "fixtures" / "factory-spec" / "valid"
INVALID_DIR = ROOT / "fixtures" / "factory-spec" / "invalid"

ERROR_CODES = {
    "MISSING_FRONTMATTER",
    "UNSUPPORTED_FORMAT",
    "MISSING_FIELD",
    "MISSING_CHECKSUM",
    "MALFORMED_CHECKSUM",
    "CHECKSUM_MISMATCH",
    "MISSING_GOAL",
    "MISSING_CRITERIA",
    "DUPLICATE_CRITERION",
    "INCOMPLETE_CRITERION",
    "TOO_LARGE",
    "NOT_APPROVED",
    "TICKET_PLAN_INVALID",
}


def _schema():
    return json.loads(SCHEMA_PATH.read_text("utf-8"))


def test_every_expected_json_matches_schema():
    schema = _schema()
    expected_files = sorted(VALID_DIR.glob("*.expected.json"))
    assert len(expected_files) == 8
    for expected in expected_files:
        jsonschema.validate(json.loads(expected.read_text("utf-8")), schema)


def test_every_invalid_fixture_names_known_error_code():
    error_files = sorted(INVALID_DIR.glob("*.error"))
    assert len(error_files) == 14
    for err in error_files:
        assert err.read_text("utf-8").strip() in ERROR_CODES


def test_every_md_has_partner_file():
    assert all((p.with_suffix(".expected.json")).exists() for p in VALID_DIR.glob("*.md"))
    assert all((p.with_suffix(".error")).exists() for p in INVALID_DIR.glob("*.md"))
