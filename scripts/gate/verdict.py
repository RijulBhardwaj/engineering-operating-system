#!/usr/bin/env python3
"""Write and check review verdicts bound to artifact content (INTERFACES section 5).

  verdict.py write  --artifact P --role goldfish|elephant|threat|sre --rubric P [--context P ...]
                    [--audit-dir DIR] [--round N]      reviewer reply text on stdin
  verdict.py check  --artifact P --require goldfish,elephant [--min-attestation audit]
                    [--max-rounds N] [--audit-dir DIR] [--json]
  verdict.py render --artifact P                       human view of the newest rounds
  verdict.py list   --artifact P                       one line per round

Files: <docs>/verdicts/<artifact-slug>.<role>.<round>.json (schemas/verdict.schema.json).
There is no --author/--reviewer/--hash/--agent argument. Identity comes from the audit log:
a `subagent_stop` event whose reply_sha256 equals sha256(stdin) gives attestation "audit";
otherwise env EOS_REVIEWER_AGENT, EOS_REVIEWER_ID and EOS_SESSION_ID give "self-asserted".
The audit-log line hash of a chained event is its audit_ref (sha256 of the raw line, no newline).

Exit codes. write: 0 written | 1 refused (WRONG_AGENT, unparsable or invalid reply) | 2 usage.
check: 0 pass | 1 failed with one or more of STALE MISSING NOT_APPROVED SELF_REVIEW WRONG_AGENT
UNATTESTED CHAIN_BROKEN | 10 ROUNDS_EXCEEDED (non-APPROVED rounds reached the cap) | 2 usage.
render/list: 0 | 2 usage. Verdicts are tamper-evident, not tamper-proof (see docs/factory/INTERFACES.md).
"""
import datetime
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "validate"))
sys.path.insert(0, str(HERE.parents[0] / "hooks"))
from _artifact import sha256_bytes, sha256_file  # noqa: E402
from _common import (EXIT_FAIL, EXIT_OK, EXIT_USAGE, EXIT_CAP_ITER, Report, load_thresholds, parser,  # noqa: E402
                     rel)
import audit_event  # noqa: E402

ROLES = ("goldfish", "elephant", "threat", "sre")
DEFAULT_ROLE_AGENTS = {"goldfish": ["requirements-analyst", "design-goldfish", "code-goldfish", "plan-goldfish"],
                       "elephant": ["design-elephant"], "threat": ["threat-modeler"], "sre": ["sre-reviewer"]}
FORBIDDEN = ("verdicts/", "build-log.md", ".claude/agent-memory/")  # matched as "/" + path segment


def _usage(msg):
    print(f"verdict: {msg}", file=sys.stderr)
    return EXIT_USAGE


def role_agents():
    try:
        import yaml
        data = yaml.safe_load((HERE.parents[0] / "factory" / "stages.yaml").read_text(encoding="utf-8"))
        m = data.get("role_agents")
        if isinstance(m, dict) and all(r in m for r in ROLES[:2]):
            return {r: list(m.get(r, DEFAULT_ROLE_AGENTS[r])) for r in ROLES}
    except Exception:  # noqa: BLE001
        pass
    return DEFAULT_ROLE_AGENTS


def resolve(path, root):
    p = pathlib.Path(path)
    if p.is_absolute() or p.exists():
        return p.resolve()
    return (pathlib.Path(root) / p).resolve()


def slug(artifact, root, docs):
    for base in (pathlib.Path(docs), pathlib.Path(root)):
        try:
            r = artifact.relative_to(base.resolve())
            return re.sub(r"[^A-Za-z0-9._-]", "-", r.with_suffix("").as_posix())
        except ValueError:
            continue
    return artifact.stem


def vdir(docs):
    return pathlib.Path(docs) / "verdicts"


def load_rounds(docs, sl, role):
    out = []
    for f in sorted(vdir(docs).glob(f"{sl}.{role}.*.json")):
        m = re.fullmatch(re.escape(f"{sl}.{role}.") + r"(\d+)\.json", f.name)
        if not m:
            continue
        try:
            out.append((int(m.group(1)), f, json.loads(f.read_text(encoding="utf-8"))))
        except ValueError:
            out.append((int(m.group(1)), f, None))
    return sorted(out, key=lambda t: t[0])


def audit_dir_of(args, root):
    return pathlib.Path(args.audit_dir or os.environ.get("EOS_AUDIT_DIR") or pathlib.Path(root) / "observability" / "audit")


def find_event(adir, reply_hashes):
    """Newest subagent_stop event whose reply_sha256 is in reply_hashes -> (event, line_hash) or (None, None)."""
    found = (None, None)
    for f in sorted(pathlib.Path(adir).glob("*.jsonl")):
        for raw in f.read_bytes().split(b"\n"):
            if not raw.strip():
                continue
            try:
                ev = json.loads(raw)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("event_type") == "subagent_stop" and ev.get("reply_sha256") in reply_hashes:
                found = (ev, audit_event.line_hash(raw))
    return found


def chain_ok(adir, ref):
    for f in sorted(pathlib.Path(adir).glob("*.jsonl")):
        ok, _, _, hashes = audit_event.verify_file(f)
        if ref in hashes:
            return ok
    return False


def parse_reply(text):
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                obj, _ = dec.raw_decode(text, i)
            except ValueError:
                continue
            if isinstance(obj, dict) and "verdict" in obj:
                return obj
    return None


def project_risk(root, docs):
    try:
        import yaml
        for c in (pathlib.Path(docs) / "project.yaml", pathlib.Path(root) / "project.yaml"):
            if c.is_file():
                return (yaml.safe_load(c.read_text(encoding="utf-8")) or {}).get("risk_tier")
    except Exception:  # noqa: BLE001
        pass
    return None


# ---------------------------------------------------------------- write
def cmd_write(a):
    root, docs = pathlib.Path(a.root).resolve(), pathlib.Path(a.docs).resolve()
    if a.role not in ROLES:
        return _usage("--role must be one of " + ", ".join(ROLES))
    art = resolve(a.artifact, root)
    rubric = resolve(a.rubric, root)
    for p in (art, rubric):
        if not p.is_file():
            return _usage(f"not a file: {p}")
    if a.role == "goldfish" and a.context:
        return _usage("goldfish verdicts take no --context (inputs[] is always empty)")
    inputs = []
    for c in a.context or []:
        cp = resolve(c, root)
        try:
            r = cp.relative_to(docs).as_posix()
        except ValueError:
            try:
                r = cp.relative_to(root).as_posix()
            except ValueError:
                return _usage(f"context outside the project: {c}")
        if any(("/" + f) in ("/" + r) for f in FORBIDDEN):
            return _usage(f"context path not allowed (verdicts, build-log, agent memory): {c}")
        base = r[len("docs/eos/"):] if r.startswith("docs/eos/") else r
        if base in ("PRD.md", "glossary.md"):
            pass
        elif fnmatch.fnmatch(base, "adr/ADR-*.md"):
            if not cp.is_file() or not re.search(r"(?im)^\W*status\W*:\W*accepted\b", cp.read_text(encoding="utf-8")):
                return _usage(f"ADR context must have Status: Accepted: {c}")
        else:
            return _usage(f"context class not allowed (PRD.md, accepted ADRs, glossary.md only): {c}")
        if not cp.is_file():
            return _usage(f"not a file: {c}")
        inputs.append({"path": r, "sha256": sha256_file(cp)})
    raw = sys.stdin.buffer.read()
    reply = parse_reply(raw.decode("utf-8", "replace"))
    if reply is None:
        print("verdict: no JSON object with a 'verdict' key found on stdin", file=sys.stderr)
        return EXIT_FAIL
    if reply.get("verdict") not in ("APPROVED", "REVISE", "REJECTED"):
        print("verdict: verdict must be APPROVED, REVISE or REJECTED", file=sys.stderr)
        return EXIT_FAIL
    reply_hash = hashlib.sha256(raw).hexdigest()
    sl = slug(art, root, docs)
    prev = load_rounds(docs, sl, a.role)
    rnd = a.round or (prev[-1][0] + 1 if prev else 1)
    if any(n == rnd for n, _, _ in prev):
        return _usage(f"round {rnd} already exists for {sl}.{a.role}")
    adir = audit_dir_of(a, root)
    ev, ref = find_event(adir, {reply_hash, hashlib.sha256(raw.strip()).hexdigest()}) if adir.is_dir() else (None, None)
    v = {"artifact": rel(art, root), "artifact_sha256": sha256_file(art), "rubric_sha256": sha256_file(rubric),
         "reply_sha256": reply_hash, "reviewer_role": a.role, "verdict": reply["verdict"], "round": rnd,
         "findings": reply.get("findings") or [], "inputs": inputs}
    if ev:
        v.update(reviewer_agent=ev.get("agent_type"), reviewer_id=ev.get("agent_id"),
                 author=ev.get("parent_session_id"), audit_ref=ref, attestation="audit")
    else:
        v.update(reviewer_agent=os.environ.get("EOS_REVIEWER_AGENT"), reviewer_id=os.environ.get("EOS_REVIEWER_ID"),
                 author=os.environ.get("EOS_SESSION_ID"), attestation="self-asserted")
    v = {k: x for k, x in v.items() if x not in (None, "")}
    if v.get("reviewer_agent") and v["reviewer_agent"] not in role_agents()[a.role]:
        print(f"WRONG_AGENT: {v['reviewer_agent']} is not a {a.role} agent", file=sys.stderr)
        return EXIT_FAIL
    if a.role == "elephant" and v.get("reviewer_agent"):
        mem = root / ".claude" / "agent-memory" / v["reviewer_agent"] / "MEMORY.md"
        if mem.is_file():
            v["memory_sha256"] = sha256_file(mem)
    v["created_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        import jsonschema
        jsonschema.validate(v, json.loads((HERE.parents[1] / "schemas" / "verdict.schema.json").read_text()),
                            format_checker=jsonschema.FormatChecker())
    except ImportError:
        pass
    except Exception as e:  # noqa: BLE001
        print(f"verdict: reply does not form a valid verdict: {getattr(e, 'message', e)}", file=sys.stderr)
        return EXIT_FAIL
    out = vdir(docs) / f"{sl}.{a.role}.{rnd}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(v, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        audit_event.append_event(adir / (v["created_at"][:10] + ".jsonl"),
                                 {"actor": "verdict.py", "event_type": "verdict_written", "status": "passed",
                                  "timestamp": v["created_at"], "artifact_path": v["artifact"],
                                  "artifact_sha256": v["artifact_sha256"], "reply_sha256": reply_hash,
                                  "resource": out.name, **({"run_id": os.environ["EOS_RUN_ID"]} if os.environ.get("EOS_RUN_ID") else {})})
    except OSError:
        pass
    print(rel(out, root))
    return EXIT_OK


# ---------------------------------------------------------------- check
def check_role(a, root, docs, art, role, min_att, cap, adir, agents):
    """Returns list of (code, message)."""
    sl = slug(art, root, docs)
    rounds = load_rounds(docs, sl, role)
    if not rounds:
        return [("MISSING", f"no {role} verdict for {rel(art, root)}")]
    n, f, v = rounds[-1]
    if not isinstance(v, dict):
        return [("MISSING", f"{rel(f, root)} is not a valid verdict file")]
    errs = []
    if v.get("artifact_sha256") != sha256_file(art):
        errs.append(("STALE", f"{role} round {n}: artifact changed since the verdict"))
    for i in v.get("inputs") or []:
        p = pathlib.Path(root) / i["path"]
        if not p.is_file():
            p = pathlib.Path(docs) / i["path"]
        if not p.is_file() or sha256_file(p) != i["sha256"]:
            errs.append(("STALE", f"{role} round {n}: context {i['path']} changed or missing"))
    if v.get("verdict") != "APPROVED":
        bad = sum(1 for _, _, x in rounds if isinstance(x, dict) and x.get("verdict") != "APPROVED")
        if bad >= cap:
            errs.append(("ROUNDS_EXCEEDED", f"{role}: {bad} non-APPROVED rounds (cap {cap})"))
        else:
            errs.append(("NOT_APPROVED", f"{role} round {n}: {v.get('verdict')}"))
    if v.get("reviewer_id") and v.get("author") and v["reviewer_id"] == v["author"]:
        errs.append(("SELF_REVIEW", f"{role} round {n}: reviewer_id equals author"))
    if v.get("reviewer_agent") and v["reviewer_agent"] not in agents[role]:
        errs.append(("WRONG_AGENT", f"{role} round {n}: {v['reviewer_agent']} is not a {role} agent"))
    if min_att == "audit" and v.get("attestation") != "audit":
        errs.append(("UNATTESTED", f"{role} round {n}: attestation is {v.get('attestation')}, audit required"))
    if v.get("attestation") == "audit" and not (v.get("audit_ref") and chain_ok(adir, v["audit_ref"])):
        errs.append(("CHAIN_BROKEN", f"{role} round {n}: audit_ref event not found or its audit file fails --verify"))
    return errs


def cmd_check(a):
    root, docs = pathlib.Path(a.root).resolve(), pathlib.Path(a.docs).resolve()
    art = resolve(a.artifact, root)
    if not art.is_file():
        return _usage(f"not a file: {art}")
    req = [r.strip() for r in a.require.split(",") if r.strip()]
    if not req or any(r not in ROLES for r in req):
        return _usage("--require must list roles from " + ", ".join(ROLES))
    min_att = a.min_attestation
    if min_att is None and project_risk(root, docs) == "high":
        min_att = "audit"
    try:
        cap = a.max_rounds or int(load_thresholds(root, plugin_root=HERE.parents[1]).get("review_max_rounds", 3))
    except Exception:  # noqa: BLE001
        cap = a.max_rounds or 3
    adir, agents = audit_dir_of(a, root), role_agents()
    rep, exceeded = Report("verdict-check"), False
    for role in req:
        errs = check_role(a, root, docs, art, role, min_att, cap, adir, agents)
        for code, msg in errs:
            rep.finding(code, "error", rel(art, root), 0, msg)
            exceeded |= code == "ROUNDS_EXCEEDED"
        if not errs:
            rep.ok()
    rc = rep.finish(json_out=a.json)
    return EXIT_CAP_ITER if exceeded else rc


# ---------------------------------------------------------------- render / list
def _newest(a):
    root, docs = pathlib.Path(a.root).resolve(), pathlib.Path(a.docs).resolve()
    art = resolve(a.artifact, root)
    return root, docs, art, {r: load_rounds(docs, slug(art, root, docs), r) for r in ROLES}


def cmd_render(a):
    root, docs, art, rs = _newest(a)
    print(f"# Verdicts for {rel(art, root)}\n\nGenerated by verdict.py render; the source is {rel(vdir(docs), root)}/.\n")
    for role in ROLES:
        for n, f, v in rs[role]:
            if not isinstance(v, dict):
                continue
            print(f"## {role} round {n}\n\nVerdict: {v['verdict']} ({v['attestation']}, {v['created_at']})\n")
            for x in v.get("findings", []):
                print(f"- {x['id']} [{x['severity']}] {x['check_id']}: {x['evidence']} ({x['status']})")
            print()
    return EXIT_OK


def cmd_list(a):
    root, docs, art, rs = _newest(a)
    for role in ROLES:
        for n, f, v in rs[role]:
            print(f"{role}\t{n}\t{v.get('verdict') if isinstance(v, dict) else 'INVALID'}\t{rel(f, root)}")
    return EXIT_OK


def main():
    import argparse
    p = parser(__doc__, project=True)
    p.formatter_class = argparse.RawDescriptionHelpFormatter
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("write", "check", "render", "list"):
        s = sub.add_parser(name)
        s.add_argument("--artifact", required=True)
        if name in ("write", "check"):
            s.add_argument("--audit-dir")
        if name == "write":
            s.add_argument("--role", required=True)
            s.add_argument("--rubric", required=True)
            s.add_argument("--context", action="append")
            s.add_argument("--round", type=int)
        if name == "check":
            s.add_argument("--require", required=True)
            s.add_argument("--min-attestation", choices=["audit"])
            s.add_argument("--max-rounds", type=int)
    # global flags may also follow the subcommand
    argv = sys.argv[1:]
    root_flags = []
    for flag in ("--root", "--docs"):
        if flag in argv:
            i = argv.index(flag)
            root_flags += argv[i:i + 2]
            del argv[i:i + 2]
    if "--json" in argv:
        argv.remove("--json")
        root_flags.append("--json")
    a = p.parse_args(root_flags + argv)
    return {"write": cmd_write, "check": cmd_check, "render": cmd_render, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
