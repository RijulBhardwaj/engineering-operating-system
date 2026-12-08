#!/usr/bin/env python3
"""Check waivers: schema, expiry, maximum lifetime, approver (G-010; WAIVER-R2, R3, R5).

  waiver-check.py --today YYYY-MM-DD [--waivers FILE] [--root DIR] [--docs DIR] [--json]

Default file: docs/eos/security/waivers.jsonl; a missing file means no waivers (pass). Errors: invalid
record, `expires` before --today (expired), `expires` more than `waiver_max_days` after --today (flagged),
approver equal to owner. Exit 0 pass, 1 findings, 2 usage.
"""
import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import (
    DEFAULT_ROOT,
    EXIT_USAGE,
    Report,
    load_thresholds,
    parser,
)


def main():
    p = parser("Check waivers.", project=True)
    p.add_argument("--today", required=True)
    p.add_argument("--waivers")
    a = p.parse_args()
    try:
        today = datetime.date.fromisoformat(a.today)
    except ValueError:
        print(f"bad --today: {a.today}", file=sys.stderr)
        return EXIT_USAGE
    import jsonschema
    schema = json.loads((DEFAULT_ROOT / "schemas" / "waiver.schema.json").read_text())
    max_days = int(load_thresholds(a.root).get("waiver_max_days", 90))
    path = pathlib.Path(a.waivers) if a.waivers else pathlib.Path(a.docs) / "security" / "waivers.jsonl"
    rep = Report("waiver-check")
    if not path.is_file():
        return rep.finish(a.json)
    for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            w = json.loads(ln)
            jsonschema.validate(w, schema)
            exp = datetime.date.fromisoformat(w["expires"])
        except (ValueError, jsonschema.ValidationError) as e:
            rep.finding("WAIVER-INVALID", "error", str(path), n, f"invalid waiver record: {getattr(e, 'message', e)}")
            continue
        if exp < today:
            rep.finding("WAIVER-R3", "error", str(path), n, f"waiver {w['id']} expired on {w['expires']}")
        elif (exp - today).days > max_days:
            rep.finding("WAIVER-R2", "error", str(path), n,
                        f"waiver {w['id']} expires in {(exp - today).days} days, more than {max_days}")
        if w["approver"] == w["owner"]:
            rep.finding("WAIVER-R5", "error", str(path), n, f"waiver {w['id']}: approver is the owner")
        rep.ok()
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
