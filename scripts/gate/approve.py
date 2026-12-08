#!/usr/bin/env python3
"""Write a human approval record bound to the bytes of an artifact and a commit (G-078).

  approve.py write --who W --what PATH --scope S --commit SHA [--root DIR] [--approvals FILE]

Sole writer of docs/eos/security/approvals.jsonl; called only by the skill eos-approve. PATH is relative to
--root. For scope gate-change, PATH is a file holding the diff printed by `_gate.py diff --root . --base REF`.
Refuses (exit 1) when PATH does not exist, when SHA is not the HEAD of --root, or when the record fails
schemas/approval.schema.json. Exit 0 prints the appended record, 2 usage.
"""
import datetime
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _artifact import sha256_file
from _common import DEFAULT_ROOT, EXIT_FAIL, EXIT_OK, EXIT_USAGE, parser


def main():
    p = parser("Write an approval record.", project=True)
    p.add_argument("action", choices=["write"])
    p.add_argument("--who", required=True)
    p.add_argument("--what", required=True)
    p.add_argument("--scope", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--approvals")
    a = p.parse_args()
    root = pathlib.Path(a.root).resolve()
    target = (root / a.what)
    if not target.is_file():
        print(f"REFUSED: artifact does not exist: {a.what}", file=sys.stderr)
        return EXIT_FAIL
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"], capture_output=True, text=True)
    if head.returncode != 0:
        print("REFUSED: no commit in --root to bind to", file=sys.stderr)
        return EXIT_FAIL
    h = head.stdout.strip()
    if len(a.commit) < 7 or not (h.startswith(a.commit)):
        print(f"REFUSED: --commit {a.commit} does not match HEAD {h[:12]}", file=sys.stderr)
        return EXIT_FAIL
    rec = {"who": a.who, "what": a.what, "artifact_sha256": sha256_file(target), "commit": h, "scope": a.scope,
           "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        import jsonschema
        schema = json.loads((DEFAULT_ROOT / "schemas" / "approval.schema.json").read_text())
        jsonschema.validate(rec, schema)
    except ImportError:
        print("jsonschema not installed; cannot validate the record", file=sys.stderr)
        return EXIT_USAGE
    except jsonschema.ValidationError as e:
        print(f"REFUSED: record invalid: {e.message}", file=sys.stderr)
        return EXIT_FAIL
    out = pathlib.Path(a.approvals) if a.approvals else pathlib.Path(a.docs) / "security" / "approvals.jsonl"
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
