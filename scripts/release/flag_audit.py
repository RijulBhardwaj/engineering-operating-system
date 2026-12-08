#!/usr/bin/env python3
"""Audit the feature-flag register (see flag-audit.sh for usage)."""
import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import EXIT_USAGE, Report, load_thresholds, main, parser  # noqa: E402


def run():
    p = parser("Audit the feature-flag register", project=True)
    p.add_argument("--register")
    p.add_argument("--today", default=datetime.date.today().isoformat())
    a = p.parse_args()
    reg = pathlib.Path(a.register) if a.register else pathlib.Path(a.docs) / "flags.json"
    r = Report("flag-audit")
    if reg.is_file():
        try:
            flags = json.loads(reg.read_text(encoding="utf-8"))
            assert isinstance(flags, list)
        except (ValueError, AssertionError):
            print(f"flag-audit: {reg} is not a JSON list", file=sys.stderr)
            return EXIT_USAGE
        win = int(load_thresholds(a.root).get("flag_expiry_days", 14))
        for i, f in enumerate(flags):
            name = f.get("name") or f"#{i}"
            for k in ("name", "owner", "expires", "removal_task"):
                if not f.get(k):
                    r.finding("FLAG-FIELD", "error", reg.name, 0, f"flag {name}: missing {k} (PD-R4)")
            if str(f.get("default", "off")).lower() != "off":
                r.finding("FLAG-DEFAULT", "error", reg.name, 0, f"flag {name}: default must be off (PD-R4)")
            try:
                exp = datetime.date.fromisoformat(f.get("expires", ""))
            except ValueError:
                r.finding("FLAG-DATE", "error", reg.name, 0, f"flag {name}: expires is not YYYY-MM-DD")
                continue
            if exp.isoformat() < a.today:
                r.finding("FLAG-EXPIRED", "error", reg.name, 0, f"flag {name} expired {exp}")
            try:
                if (exp - datetime.date.fromisoformat(f["created"])).days > win:
                    r.finding("FLAG-WINDOW", "warn", reg.name, 0, f"flag {name}: expiry window exceeds {win} days (proposal)")
            except (KeyError, ValueError):
                pass
            r.ok()
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
