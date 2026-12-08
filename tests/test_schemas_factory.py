"""Fixture-driven tests for the factory schemas (schemas/*.schema.json, wave 1A).

Each tests/fixtures/schemas/<name>/ directory holds files named valid*.json (must validate)
and invalid-*.json (must fail).
"""
import json
import pathlib

import jsonschema
import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "fixtures" / "schemas"
NEW = ["verdict", "approval", "waiver", "lint-result", "threat-model", "features",
       "review-findings", "agent-permissions", "run-state", "escalation"]
CASES = sorted(f for d in FIX.iterdir() if d.is_dir() for f in d.glob("*.json"))


def load(name):
    return json.loads((REPO / "schemas" / f"{name}.schema.json").read_text())


def errors(path):
    schema = load(path.parent.name)
    inst = json.loads(path.read_text())
    return list(jsonschema.Draft7Validator(schema, format_checker=jsonschema.FormatChecker()).iter_errors(inst))


@pytest.mark.parametrize("path", CASES, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_fixture(path):
    errs = errors(path)
    if path.stem.startswith("valid"):
        assert not errs, [e.message for e in errs]
    else:
        assert path.stem.startswith("invalid-")
        assert errs, "invalid fixture unexpectedly validated"


@pytest.mark.parametrize("name", NEW + ["audit-event", "project"])
def test_schema_is_valid_and_has_both_fixture_kinds(name):
    jsonschema.Draft7Validator.check_schema(load(name))
    files = [p.stem for p in (FIX / name).glob("*.json")]
    assert any(f.startswith("valid") for f in files)
    assert any(f.startswith("invalid-") for f in files)


def test_audit_event_required_unchanged_and_open():
    s = load("audit-event")
    assert s["required"] == ["timestamp", "actor", "event_type", "status"]
    assert s["properties"]["status"]["enum"] == ["started", "passed", "failed", "blocked"]
    assert s.get("additionalProperties", True) is not False


def test_project_required_unchanged():
    assert load("project")["required"] == ["project_id", "name", "status"]
