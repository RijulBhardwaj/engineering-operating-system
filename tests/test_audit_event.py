import json

import jsonschema

from conftest import REPO, jsonl, run, script

AE = script("hooks/audit-event.sh")
SCHEMA = json.loads((REPO / "schemas/audit-event.schema.json").read_text())


def test_cli_event_is_schema_valid(tmp_path):
    p = run([AE, "--dir", tmp_path, "--type", "stage.done", "--status", "passed", "--actor", "x",
             "--project", "p1", "--details", '{"k": 1}', "--evidence", '["a.md"]'])
    assert p.returncode == 0, p.out
    (ev,) = jsonl(next(tmp_path.glob("*.jsonl")))
    jsonschema.validate(ev, SCHEMA, format_checker=jsonschema.FormatChecker())
    assert ev["project_id"] == "p1" and ev["details"] == {"k": 1}


def test_appends_one_line_per_call(tmp_path):
    for _ in range(3):
        run([AE, "--dir", tmp_path, "--type", "t", "--status", "started"])
    assert len(jsonl(next(tmp_path.glob("*.jsonl")))) == 3


def test_invalid_status_rejected(tmp_path):
    p = run([AE, "--dir", tmp_path, "--type", "t", "--status", "weird"])
    assert p.returncode == 2 and not list(tmp_path.glob("*.jsonl"))


def test_details_must_be_object(tmp_path):
    assert run([AE, "--dir", tmp_path, "--type", "t", "--status", "passed", "--details", "[1]"]).returncode == 2


def test_hook_mode_maps_event_and_never_fails(tmp_path):
    payload = json.dumps({"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "session_id": "s9"})
    p = run([AE, "--hook", "--dir", tmp_path], input=payload)
    assert p.returncode == 0
    (ev,) = jsonl(next(tmp_path.glob("*.jsonl")))
    jsonschema.validate(ev, SCHEMA)
    assert ev["status"] == "failed" and ev["session_id"] == "s9" and ev["resource"] == "Bash"


def test_hook_mode_garbage_input_exit_0(tmp_path):
    p = run([AE, "--hook", "--dir", tmp_path], input="not json{")
    assert p.returncode == 0 and not list(tmp_path.glob("*.jsonl"))


def test_help():
    assert "--hook" in run([AE, "--help"]).out
