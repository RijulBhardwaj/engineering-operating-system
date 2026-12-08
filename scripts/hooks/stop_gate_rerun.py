#!/usr/bin/env python3
"""Strict Stop / TaskCompleted hook (opt-in, G-043): re-run the quick gate; block while it fails, up to a cap.

stdin: Claude Code hook JSON (session_id used as the counter key; Live-unverified).
Gate command: `--cmd CMD` or $EOS_STOP_GATE_CMD, run with `bash -c` in the project dir;
default `bash <plugin>/scripts/gate/run.sh --quick <project>`.
Cap: `--max N` or $EOS_STOP_GATE_MAX, else `loop_max_iterations` from the thresholds file (5).
Counter file: <audit-dir>/stop-gate.counts.json, per session.
Exit 0 allow: gate passed (counter reset), gate skipped (3) or misconfigured (2), or the
cap is reached (an audit event `stop_gate_cap` records that the gate was still failing).
Exit 2 block: gate failing below the cap; the output tail is on stderr.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / "validate"))
from _hooklib import audit_dir, block, emit, guarded, project_dir, read_payload  # noqa: E402


def cap_default(proj):
    try:
        from _common import load_thresholds
        return int(load_thresholds(proj, plugin_root=HERE.parents[1]).get("loop_max_iterations", 5))
    except Exception:  # noqa: BLE001
        return 5


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmd")
    ap.add_argument("--max", type=int)
    a = ap.parse_args()
    p = read_payload()
    proj = project_dir(p)
    cmd = a.cmd or os.environ.get("EOS_STOP_GATE_CMD") or f'bash "{HERE.parents[0] / "gate" / "run.sh"}" --quick "{proj}"'
    cap = a.max or int(os.environ.get("EOS_STOP_GATE_MAX") or 0) or cap_default(proj)
    sid = str(p.get("session_id") or "default")
    cf = audit_dir(p) / "stop-gate.counts.json"
    try:
        counts = json.loads(cf.read_text())
    except (OSError, ValueError):
        counts = {}

    def save():
        cf.parent.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps(counts))

    r = subprocess.run(["bash", "-c", cmd], cwd=proj, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0 or r.returncode in (2, 3):
        counts.pop(sid, None)
        save()
        if r.returncode:
            print(f"eos-hook: stop gate exited {r.returncode} (skipped or misconfigured); not blocking", file=sys.stderr)
        return 0
    n = counts.get(sid, 0) + 1
    counts[sid] = n
    save()
    if n > cap:
        counts.pop(sid, None)
        save()
        emit(p, "stop_gate_cap", "failed", "stop-gate-hook", details={"cap": cap, "exit_code": r.returncode})
        print(f"eos-hook: stop gate still failing after {cap} blocks; allowing stop. Escalate to the user.", file=sys.stderr)
        return 0
    tail = "\n".join(out.splitlines()[-30:])
    return block(f"quick gate failed (exit {r.returncode}), block {n}/{cap}. Fix the code, do not loosen the gate.\n{tail}")


if __name__ == "__main__":
    sys.exit(guarded(main))
