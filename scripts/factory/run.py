#!/usr/bin/env python3
"""EOS factory runner: stage entry/exit checks, run-state.json writer, caps, escalation, resume.

Usage: run.py <subcommand> [--root DIR] [--docs DIR] [--json] [options]
  init [--lane feature|fix] [--profile P] [--cap KEY=N ...]   create docs/eos/run-state.json
  status                         stage, status, next action, open escalations (exit 0)
  enter --stage N                predecessor passed in state AND its exit commands pass now
  check [--stage N]              run the stage's exit commands; no state change
  advance                        caps, check, no open escalation; then mark passed, start next stage
  resume [--accept-tree]         exit 1 TREE_CHANGED if an in-progress stage's tree hash differs
  caps [--add-round] [--add-iteration]   record a review round / build iteration, evaluate caps
  escalate --reason R --detail T [--stage N]   open an escalation (wraps escalate.py)
  resolve --id ESC-n [--approvals FILE]        resolve it; needs a human approval record
  walk --walk FILE --dry-run [--workdir DIR] [--keep]   replay recorded stage outputs offline

Exit: 0 ok, 1 refusal or failed check, 2 usage. Other builders' scripts are called only through
their documented CLIs; a missing script is recorded `unavailable` and fails the stage closed.
Only this script writes run-state.json. Stage table: stages.yaml (next to this file).
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "validate"))
import escalate  # noqa: E402

PLUGIN = HERE.parents[1]
LAST = 12


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


class Ctx:
    def __init__(self, a):
        self.root = pathlib.Path(a.root).resolve()
        self.docs = pathlib.Path(a.docs).resolve() if a.docs else self.root / "docs" / "eos"
        self.plugin = pathlib.Path(a.plugin_root).resolve() if a.plugin_root else PLUGIN
        self.stages_file = pathlib.Path(a.stages) if a.stages else HERE / "stages.yaml"
        self.json = a.json
        self._cfg = None

    @property
    def state_path(self):
        return self.docs / "run-state.json"

    @property
    def cfg(self):
        if self._cfg is None:
            import yaml
            self._cfg = yaml.safe_load(self.stages_file.read_text(encoding="utf-8"))
        return self._cfg

    def stage_def(self, n):
        return next(s for s in self.cfg["stages"] if s["id"] == n)

    def load(self):
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def save(self, st):
        st["updated_at"] = now()
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(st, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, self.state_path)


def out(ctx, data, text):
    print(json.dumps(data, sort_keys=True) if ctx.json else text)


def err(msg):
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------- helpers

def git(ctx, *args):
    try:
        p = subprocess.run(["git", "-C", str(ctx.root), *args], capture_output=True, timeout=60)
        return p.returncode, p.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, b""


def head_commit(ctx):
    rc, o = git(ctx, "rev-parse", "HEAD")
    return o.decode().strip() if rc == 0 else ""


def base_ref(ctx):
    """Same default as gate/run.sh: origin/HEAD, else HEAD~1, else the unresolvable word NONE."""
    for ref in ("origin/HEAD", "HEAD~1"):
        if git(ctx, "rev-parse", "--verify", "-q", ref + "^{commit}")[0] == 0:
            return ref
    return "NONE"


def tree_sha256(ctx):
    """Hash of project files (tracked plus untracked-not-ignored) excluding files the runner and
    escalate.py write themselves: run-state.json, <docs>/escalations.jsonl, observability/** and
    gate-report.json."""
    rc, o = git(ctx, "ls-files", "-z", "-c", "-o", "--exclude-standard")
    if rc == 0 and o:
        rels = sorted(set(x for x in o.decode().split("\0") if x))
    else:
        rels = []
        for dp, dn, fn in os.walk(ctx.root):
            dn[:] = [d for d in dn if d != ".git"]
            rels += [os.path.relpath(os.path.join(dp, f), ctx.root) for f in fn]
        rels.sort()
    skip = {ctx.state_path, (ctx.docs / "escalations.jsonl").resolve()}
    h = hashlib.sha256()
    for rel in rels:
        p = ctx.root / rel
        if (p.resolve() in skip or rel.split(os.sep)[0] == "observability"
                or os.path.basename(rel) == "gate-report.json" or not p.is_file()):
            continue
        h.update(rel.encode() + b"\0" + hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()


def accepted_adrs(ctx):
    res = []
    for f in sorted((ctx.docs / "adr").glob("ADR-*.md")):
        m = re.match(r"ADR-(\d+)", f.name)
        if m and re.search(r"^\W*status\W*accepted", f.read_text(encoding="utf-8"), re.I | re.M):
            res.append(int(m.group(1)))
    return res


def needs_adr(ctx):
    try:
        data = json.loads((ctx.docs / "features.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    tasks = data.get("tasks", data.get("features", [])) if isinstance(data, dict) else data
    return any(isinstance(t, dict) and t.get("needs_adr") is True for t in tasks or [])


def audit_cost(ctx, run_id):
    d = pathlib.Path(os.environ.get("EOS_AUDIT_DIR") or ctx.root / "observability" / "audit")
    total = 0.0
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("run_id") == run_id and isinstance(ev.get("cost_usd"), (int, float)):
                total += ev["cost_usd"]
    return total


def emit_audit(ctx, etype, st, stage, **extra):
    escalate.audit(ctx.root, etype, "passed", {"run_id": st["run_id"], "stage": stage, **extra})


# ---------------------------------------------------------------- exit commands

def subst(ctx, st, s, **kw):
    vals = {"root": str(ctx.root), "docs": str(ctx.docs), "profile": st["profile"],
            "commit": st.get("commit") or head_commit(ctx) or "HEAD",
            "today": datetime.date.today().isoformat(), "base": base_ref(ctx), "plugin": str(ctx.plugin), **kw}
    return s.format(**vals)


def run_cmd(ctx, st, cmd, **kw):
    argv = shlex.split(subst(ctx, st, cmd, **kw))
    script = ctx.plugin / "scripts" / argv[0]
    res = {"check": cmd.split()[0], "cmd": " ".join(argv)}
    if not script.is_file():
        return {**res, "status": "unavailable", "exit": None, "detail": f"script not found: scripts/{argv[0]}"}
    if script.suffix == ".py":
        full = [sys.executable, str(script)]
    elif script.suffix == ".sh":
        full = ["bash", str(script)]
    else:
        full = [str(script)]
    env = {**os.environ, "EOS_RUN_ID": st["run_id"], "EOS_PROJECT_DIR": str(ctx.root)}
    try:
        p = subprocess.run(full + argv[1:], cwd=ctx.root, env=env, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.SubprocessError) as e:
        return {**res, "status": "unavailable", "exit": None, "detail": str(e)}
    status = "pass" if p.returncode == 0 else "fail"
    detail = "" if status == "pass" else (p.stdout + p.stderr).strip()[-400:]
    if p.returncode == 3:
        detail = "skipped (exit 3) is never a pass; " + detail
    return {**res, "status": status, "exit": p.returncode, "detail": detail}


def eval_entries(ctx, st, entries):
    results = []
    for e in entries:
        if "cmd" in e:
            results.append(run_cmd(ctx, st, e["cmd"]))
        elif "for_each_adr" in e:
            ns = accepted_adrs(ctx)
            if not ns:
                results.append({"check": "adr-accepted", "status": "fail", "exit": 1, "detail": "no ADR with Status: Accepted"})
            for n in ns:
                results.append(run_cmd(ctx, st, e["for_each_adr"], n=n))
        elif "exists" in e:
            ok = (ctx.docs / e["exists"]).is_file()
            results.append({"check": f"exists:{e['exists']}", "status": "pass" if ok else "fail",
                            "exit": 0 if ok else 1, "detail": "" if ok else f"missing {e['exists']}"})
        elif "contains" in e:
            c = e["contains"]
            try:
                ok = re.search(c["pattern"], (ctx.docs / c["file"]).read_text(encoding="utf-8"), re.I) is not None
            except OSError:
                ok = False
            results.append({"check": f"contains:{c['file']}", "status": "pass" if ok else "fail",
                            "exit": 0 if ok else 1, "detail": "" if ok else f"{c['file']} lacks /{c['pattern']}/"})
        elif "json_prefix" in e:
            c = e["json_prefix"]
            try:
                v = json.loads((ctx.docs / c["file"]).read_text(encoding="utf-8")).get(c["key"])
                ok = isinstance(v, str) and v.startswith(c["prefix"])
            except (OSError, ValueError, AttributeError):
                ok = False
            if not ok and c["file"] == "gate-report.json":
                try:
                    v = json.loads((ctx.root / c["file"]).read_text(encoding="utf-8")).get(c["key"])
                    ok = isinstance(v, str) and v.startswith(c["prefix"])
                except (OSError, ValueError, AttributeError):
                    pass
            results.append({"check": f"json:{c['file']}:{c['key']}", "status": "pass" if ok else "fail",
                            "exit": 0 if ok else 1, "detail": "" if ok else f"{c['key']} does not start with {c['prefix']}"})
        elif "branch" in e:
            b = e["branch"]
            results += eval_entries(ctx, st, b["then"] if (ctx.docs / b["exists"]).is_file() else b["else"])
        else:
            results.append({"check": "config", "status": "fail", "exit": 1, "detail": f"unknown exit entry {e}"})
    return results


def check_stage(ctx, st, n):
    """Returns (ok, results). Fail closed: anything but pass fails; no entries also fails."""
    entries = ctx.stage_def(n).get("exit") or []
    results = eval_entries(ctx, st, entries) if entries else []
    ok = bool(results) and all(r["status"] == "pass" for r in results)
    return ok, results


def render(results):
    return "\n".join(f"  [{r['status']}] {r.get('cmd') or r['check']}"
                     + (f" - {r['detail']}" if r.get("detail") else "") for r in results)


# ---------------------------------------------------------------- state helpers

def lane_skips(ctx, st_lane):
    """stage id -> reason for skipped stages of a lane."""
    if st_lane != "fix":
        return {}
    fl = ctx.cfg["fix_lane"]
    skip = {n: "fix lane: stages 1-4 skipped" for n in fl["skipped"]}
    if needs_adr(ctx):
        skip.pop(4, None)
    skip.update({n: "fix lane: optional stage" for n in fl["optional"]})
    return skip


def active_stages(st):
    return [n for n in range(1, LAST + 1) if st["stages"][str(n)]["status"] != "skipped_by_lane"]


def predecessor(st, n):
    prev = [m for m in active_stages(st) if m < n]
    return prev[-1] if prev else None


def successor(st, n):
    nxt = [m for m in active_stages(st) if m > n]
    return nxt[0] if nxt else None


def hist(st, frm, to, reason):
    st["history"].append({"at": now(), "from": frm, "to": to, "reason": reason})


def sync_open(ctx, st):
    st["open_escalations"] = len(escalate.open_ids(ctx.docs))
    return st["open_escalations"]


def next_action(ctx, st):
    n = st["stage"]
    d = ctx.stage_def(n)
    if st["stage_status"] == "passed" and successor(st, n) is None:
        return "run complete"
    return f"stage {n} ({d['name']}): run {', '.join(d['runs'])}; then `run.py advance`"


# ---------------------------------------------------------------- commands

def cmd_init(ctx, a):
    if ctx.state_path.exists():
        err(f"run-state exists: {ctx.state_path}")
        return 1
    try:
        from _common import load_thresholds
        th = load_thresholds(ctx.root, ctx.plugin)
    except Exception:  # thresholds are optional; fall back to documented defaults
        th = {}
    caps = {"max_rounds": int(th.get("review_max_rounds", 3)), "max_iterations": int(th.get("loop_max_iterations", 5)),
            "max_seconds": th.get("max_seconds", 3600), "max_cost_usd": th.get("max_cost_usd", 5)}
    for kv in a.cap or []:
        k, _, v = kv.partition("=")
        if k not in caps or not v:
            err(f"bad --cap {kv}")
            return 2
        try:
            caps[k] = int(v) if k in ("max_rounds", "max_iterations") else float(v)
        except ValueError:
            err(f"bad --cap {kv}")
            return 2
    ts = now()
    st = {"schema_version": 1,
          "run_id": f"run-{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%S}-{secrets.token_hex(3)}",
          "lane": a.lane, "profile": a.profile, "stage": 1, "stage_status": "in_progress", "iteration": 0,
          "tree_sha256": "", "commit": head_commit(ctx), "caps": caps, "open_escalations": 0,
          "history": [], "started_at": ts, "updated_at": ts,
          "stages": {str(n): {"status": "pending", "rounds": 0, "evidence": [], "last_exit": None} for n in range(1, LAST + 1)}}
    for n, why in lane_skips(ctx, a.lane).items():
        st["stages"][str(n)].update(status="skipped_by_lane", reason=why)
    first = active_stages(st)[0]
    st["stage"] = first
    st["stages"][str(first)].update(status="in_progress", entered_at=ts)
    hist(st, None, first, f"init lane={a.lane} profile={a.profile}")
    st["tree_sha256"] = tree_sha256(ctx)
    ctx.save(st)
    emit_audit(ctx, "stage_enter", st, first)
    out(ctx, {"run_id": st["run_id"], "stage": first}, f"{st['run_id']} initialised, stage {first}")
    return 0


def need_state(ctx):
    st = ctx.load()
    if st is None:
        err(f"no run-state at {ctx.state_path}; run `run.py init`")
    return st


def cmd_status(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    ids = escalate.open_ids(ctx.docs)
    data = {"run_id": st["run_id"], "lane": st["lane"], "profile": st["profile"], "stage": st["stage"],
            "stage_status": st["stage_status"], "next": next_action(ctx, st), "open_escalations": ids,
            "stages": {k: v["status"] for k, v in st["stages"].items()}}
    out(ctx, data, f"{st['run_id']} lane={st['lane']} profile={st['profile']}\n"
                   f"stage {st['stage']} {st['stage_status']}\nnext: {data['next']}\n"
                   f"open escalations: {', '.join(ids) or 'none'}")
    return 0


def cmd_check(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = a.stage or st["stage"]
    if not 1 <= n <= LAST:
        return 2
    if st["stages"][str(n)]["status"] == "skipped_by_lane":
        out(ctx, {"stage": n, "ok": True, "skipped": True}, f"stage {n} skipped by lane")
        return 0
    ok, res = check_stage(ctx, st, n)
    out(ctx, {"stage": n, "ok": ok, "results": res}, f"stage {n} {'PASS' if ok else 'FAIL'}\n{render(res)}")
    return 0 if ok else 1


def cmd_enter(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = a.stage
    if not 1 <= n <= LAST:
        return 2
    if st["stages"][str(n)]["status"] == "skipped_by_lane":
        err(f"stage {n} is skipped_by_lane")
        return 1
    pre = predecessor(st, n)
    if pre is not None:
        if st["stages"][str(pre)]["status"] != "passed":
            err(f"entry refused: stage {pre} is {st['stages'][str(pre)]['status']}, not passed")
            return 1
        ok, res = check_stage(ctx, st, pre)
        if not ok:
            err(f"entry refused: stage {pre} exit commands no longer pass\n{render(res)}")
            return 1
    ts = now()
    for m in range(n + 1, LAST + 1):
        s = st["stages"][str(m)]
        if s["status"] != "skipped_by_lane":
            s.update(status="pending")
            s.pop("exited_at", None)
    st["stages"][str(n)].update(status="in_progress", entered_at=ts)
    st["stages"][str(n)].pop("exited_at", None)
    hist(st, st["stage"], n, "enter")
    st.update(stage=n, stage_status="in_progress", commit=head_commit(ctx), tree_sha256=tree_sha256(ctx))
    sync_open(ctx, st)
    ctx.save(st)
    emit_audit(ctx, "stage_enter", st, n)
    out(ctx, {"stage": n}, f"entered stage {n}")
    return 0


def eval_caps(ctx, st):
    """Open escalations for any cap reached on the current stage. Returns list of new ids."""
    n = st["stage"]
    if st["stages"][str(n)]["status"] not in ("in_progress", "escalated"):
        return []
    caps = st["caps"]
    breaches = []
    rounds = st["stages"][str(n)].get("rounds", 0)
    if "max_rounds" in caps and rounds >= caps["max_rounds"]:
        breaches.append(("review_rounds", f"stage {n} reached {rounds} rounds (cap {caps['max_rounds']})"))
    if "max_iterations" in caps and st["iteration"] >= caps["max_iterations"]:
        breaches.append(("loop_cap", f"iteration {st['iteration']} reached cap {caps['max_iterations']}"))
    if "max_seconds" in caps:
        el = (datetime.datetime.now(datetime.timezone.utc) - parse_ts(st["started_at"])).total_seconds()
        if el > caps["max_seconds"]:
            breaches.append(("wall_clock", f"{int(el)}s elapsed exceeds cap {caps['max_seconds']}s"))
    if "max_cost_usd" in caps:
        c = audit_cost(ctx, st["run_id"])
        if c > caps["max_cost_usd"]:
            breaches.append(("cost", f"cost ${c:.2f} exceeds cap ${caps['max_cost_usd']}"))
    seen = {(r["run_id"], r["stage"], r["reason"]) for r in escalate.latest(ctx.docs).values()}
    new = []
    for reason, detail in breaches:
        if (st["run_id"], n, reason) in seen:  # open, or resolved by a human for this stage
            continue
        new.append(escalate.open_escalation(ctx.root, ctx.docs, st["run_id"], n, reason, detail))
    if new or escalate.open_ids(ctx.docs):
        mark_escalated(ctx, st, f"cap: {','.join(new)}" if new else "open escalation")
    return new


def mark_escalated(ctx, st, why):
    n = st["stage"]
    if st["stage_status"] != "escalated":
        hist(st, "in_progress", "escalated", why)
    st["stage_status"] = "escalated"
    st["stages"][str(n)]["status"] = "escalated"
    sync_open(ctx, st)
    ctx.save(st)


def cmd_caps(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = st["stage"]
    if a.add_round:
        st["stages"][str(n)]["rounds"] = st["stages"][str(n)].get("rounds", 0) + 1
    if a.add_iteration:
        st["iteration"] += 1
    if a.add_round or a.add_iteration:
        ctx.save(st)
    new = eval_caps(ctx, st)
    out(ctx, {"stage": n, "rounds": st["stages"][str(n)].get("rounds", 0), "iteration": st["iteration"],
              "escalations": new},
        f"stage {n} rounds={st['stages'][str(n)].get('rounds', 0)} iteration={st['iteration']}"
        + (f"; escalated {', '.join(new)}" if new else ""))
    return 1 if new else 0


def cmd_advance(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = st["stage"]
    if st["stage_status"] not in ("in_progress", "escalated"):
        err(f"stage {n} is {st['stage_status']}, nothing to advance")
        return 1
    eval_caps(ctx, st)
    problems = []
    ok, res = check_stage(ctx, st, n)
    if not ok:
        problems.append(f"stage {n} exit commands failed\n{render(res)}")
    ids = escalate.open_ids(ctx.docs)
    if ids:
        problems.append(f"open escalations block advance: {', '.join(ids)}")
    if problems:
        err("advance refused\n" + "\n".join(problems))
        out(ctx, {"advanced": False, "results": res, "open_escalations": ids}, "") if ctx.json else None
        return 1
    ts = now()
    cur = st["stages"][str(n)]
    cur.update(status="passed", exited_at=ts, last_exit=0)
    cur["evidence"] = sorted(set(cur.get("evidence", []) + [r["check"] for r in res]))
    nxt = successor(st, n)
    if nxt is None:
        st["stage_status"] = "passed"
        hist(st, n, n, "final stage passed")
    else:
        st["stages"][str(nxt)].update(status="in_progress", entered_at=ts)
        st.update(stage=nxt, stage_status="in_progress")
        hist(st, n, nxt, "advance")
    st.update(commit=head_commit(ctx), tree_sha256=tree_sha256(ctx))
    sync_open(ctx, st)
    ctx.save(st)
    emit_audit(ctx, "stage_exit", st, n)
    if nxt:
        emit_audit(ctx, "stage_enter", st, nxt)
    out(ctx, {"advanced": True, "from": n, "to": nxt}, f"stage {n} passed; " + (f"stage {nxt} in progress" if nxt else "run complete"))
    return 0


def cmd_resume(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = st["stage"]
    cur = tree_sha256(ctx)
    if st["stage_status"] in ("in_progress", "escalated") and cur != st["tree_sha256"]:
        if not a.accept_tree:
            err(f"TREE_CHANGED: stage {n} tree hash differs from saved ({st['tree_sha256'][:12]} vs {cur[:12]}); "
                "review the changes, then `run.py resume --accept-tree`")
            return 1
        hist(st, n, n, "tree change accepted on resume")
        st["tree_sha256"] = cur
        ctx.save(st)
    out(ctx, {"stage": n, "next": next_action(ctx, st)}, next_action(ctx, st))
    return 0


def cmd_escalate(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    n = a.stage or st["stage"]
    eid = escalate.open_escalation(ctx.root, ctx.docs, st["run_id"], n, a.reason, a.detail)
    if n == st["stage"]:
        mark_escalated(ctx, st, f"escalate {eid}")
    else:
        sync_open(ctx, st)
        ctx.save(st)
    out(ctx, {"id": eid}, eid)
    return 0


def cmd_resolve(ctx, a):
    st = need_state(ctx)
    if st is None:
        return 1
    code, msg = escalate.resolve_escalation(ctx.root, ctx.docs, a.id, a.approvals)
    (print if code == 0 else err)(msg)
    if code == 0:
        sync_open(ctx, st)
        n = st["stage"]
        if st["stage_status"] == "escalated" and st["open_escalations"] == 0:
            st["stage_status"] = "in_progress"
            st["stages"][str(n)]["status"] = "in_progress"
            if st["stages"][str(n)].get("rounds", 0) >= st["caps"].get("max_rounds", 10**9):
                st["stages"][str(n)]["rounds"] = 0
            hist(st, "escalated", "in_progress", f"resolved {a.id}")
        ctx.save(st)
    return code


# ---------------------------------------------------------------- walk (dry run)

STAGE_ARTIFACT = {1: "PRD.md", 2: "design.md", 3: "design.md", 4: None, 8: "review-findings.md"}


def _inside(base, rel):
    p = (base / rel).resolve()
    if base.resolve() not in p.parents and p != base.resolve():
        raise ValueError(f"path escapes {base}: {rel}")
    return p


def _walk_run(ctx, workdir, argv, label):
    argv = [sys.executable if x == "python3" and i == 0 else x for i, x in enumerate(
        shlex.split(" ".join(argv)) if isinstance(argv, list) and len(argv) == 1 else argv)]
    argv = [x.replace("{root}", str(ctx.root)).replace("{docs}", str(ctx.docs)).replace("{plugin}", str(ctx.plugin)) for x in argv]
    try:
        p = subprocess.run(argv, cwd=ctx.root, capture_output=True, text=True, timeout=900,
                           env={**os.environ, "EOS_PROJECT_DIR": str(ctx.root)})
    except (OSError, subprocess.SubprocessError) as e:
        return 127, f"{label}: {e}"
    return p.returncode, (p.stdout + p.stderr).strip()[-400:]


def _snapshot(ctx):
    if git(ctx, "rev-parse", "--git-dir")[0] != 0:
        git(ctx, "init", "-q")
    git(ctx, "add", "-A")
    subprocess.run(["git", "-C", str(ctx.root), "-c", "user.name=walk", "-c", "user.email=walk@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "walk snapshot"],
                   capture_output=True)


def cmd_walk(ctx, a, ns):
    if not a.dry_run:
        err("walk needs --dry-run (no live mode: it never starts claude or the network)")
        return 2
    wf = pathlib.Path(a.walk).resolve()
    try:
        walk = json.loads(wf.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        err(f"cannot read walk file: {e}")
        return 2
    base = ctx.plugin / "examples" / "sample-app"
    if not base.is_dir():
        err(f"missing {base}")
        return 2
    tmp = None
    if a.workdir:
        wd = pathlib.Path(a.workdir).resolve()
        if wd.exists() and any(wd.iterdir()):
            err("--workdir must be empty or absent")
            return 2
    else:
        tmp = tempfile.mkdtemp(prefix="eos-walk-")
        wd = pathlib.Path(tmp)
    shutil.copytree(base, wd, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
    ns.root, ns.docs = str(wd), None
    wctx = Ctx(ns)
    wctx.plugin, wctx.stages_file, wctx._cfg = ctx.plugin, ctx.stages_file, ctx._cfg
    result = {"stages": [], "passed": False}
    try:
        _snapshot(wctx)
        ia = argparse.Namespace(lane=walk.get("lane", "feature"), profile=walk.get("profile", "standard"), cap=None)
        if cmd_init(wctx, ia) != 0:
            return 1
        st = wctx.load()
        steps = walk.get("steps", [])
        for n in active_stages(st):
            rec = {"stage": n, "steps": [], "advance_exit": None}
            result["stages"].append(rec)
            fail = False
            for step in [s for s in steps if s.get("stage") == n]:
                code, why = _do_step(wctx, wf.parent, step, n)
                rec["steps"].append({"exit": code, "detail": why})
                if code != 0:
                    fail = True
                    break
            if not fail:
                rec["advance_exit"] = cmd_advance(wctx, argparse.Namespace())
                fail = rec["advance_exit"] != 0
            if fail:
                break
        st = wctx.load()
        result["passed"] = st["stage"] == LAST and st["stage_status"] == "passed"
        (wd / "walk-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        out(ctx, result, f"walk {'passed' if result['passed'] else 'FAILED'} at stage {st['stage']} ({st['stage_status']}); "
                         f"result: {wd / 'walk-result.json'}")
        return 0 if result["passed"] else 1
    except ValueError as e:
        err(str(e))
        return 2
    finally:
        if tmp and not a.keep:
            shutil.rmtree(tmp, ignore_errors=True)


def _do_step(wctx, wdir, step, n):
    for pair in step.get("copy", []):
        src, dst = _inside(wdir, pair[0]), _inside(wctx.root, pair[1])
        if not src.exists():
            return 1, f"missing recorded file {pair[0]}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)
    for role, rfile in (step.get("reply") or {}).items():
        art = step.get("artifact") or STAGE_ARTIFACT.get(n)
        if not art or not step.get("rubric"):
            return 1, "reply step needs `artifact` and `rubric`"
        v = wctx.plugin / "scripts" / "gate" / "verdict.py"
        if not v.is_file():
            return 1, "unavailable: scripts/gate/verdict.py"
        cmd = [sys.executable, str(v), "write", "--artifact", str(wctx.docs / art), "--role", role,
               "--rubric", str(_inside(wctx.root, step["rubric"]))]
        for c in step.get("context", []):
            cmd += ["--context", str(_inside(wctx.root, c))]
        p = subprocess.run(cmd, cwd=wctx.root, input=_inside(wdir, rfile).read_bytes(), capture_output=True)
        if p.returncode != 0:
            return p.returncode, (p.stdout + p.stderr).decode(errors="replace")[-400:]
    ap = step.get("approve")
    if ap:
        s = wctx.plugin / "scripts" / "gate" / "approve.py"
        if not s.is_file() or not ap.get("what"):
            return 1, "unavailable: scripts/gate/approve.py (or approve.what missing)"
        _snapshot(wctx)
        p = subprocess.run([sys.executable, str(s), "write", "--who", ap["who"], "--what", ap["what"], "--scope", ap["scope"],
                            "--commit", head_commit(wctx)], cwd=wctx.root, capture_output=True, text=True)
        if p.returncode != 0:
            return p.returncode, (p.stdout + p.stderr)[-400:]
    for c in step.get("run", []):
        code, why = _walk_run(wctx, wctx.root, [c] if isinstance(c, str) else c, c)
        if code != 0:
            return code, why
    return 0, ""


# ---------------------------------------------------------------- main

def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=".")
    common.add_argument("--docs")
    common.add_argument("--json", action="store_true")
    common.add_argument("--plugin-root", help=argparse.SUPPRESS)
    common.add_argument("--stages", help=argparse.SUPPRESS)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init", parents=[common])
    s.add_argument("--lane", choices=("feature", "fix"), default="feature")
    s.add_argument("--profile", choices=("lite", "standard", "strict"), default="standard")
    s.add_argument("--cap", action="append")
    sub.add_parser("status", parents=[common])
    s = sub.add_parser("enter", parents=[common])
    s.add_argument("--stage", type=int, required=True)
    s = sub.add_parser("check", parents=[common])
    s.add_argument("--stage", type=int)
    sub.add_parser("advance", parents=[common])
    s = sub.add_parser("resume", parents=[common])
    s.add_argument("--accept-tree", action="store_true")
    s = sub.add_parser("caps", parents=[common])
    s.add_argument("--add-round", action="store_true")
    s.add_argument("--add-iteration", action="store_true")
    s = sub.add_parser("escalate", parents=[common])
    s.add_argument("--stage", type=int)
    s.add_argument("--reason", required=True, choices=escalate.REASONS)
    s.add_argument("--detail", required=True)
    s = sub.add_parser("resolve", parents=[common])
    s.add_argument("--id", required=True)
    s.add_argument("--approvals")
    s = sub.add_parser("walk", parents=[common])
    s.add_argument("--walk", required=True)
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--workdir")
    s.add_argument("--keep", action="store_true")
    return p


COMMANDS = {"init": cmd_init, "status": cmd_status, "enter": cmd_enter, "check": cmd_check, "advance": cmd_advance,
            "resume": cmd_resume, "caps": cmd_caps, "escalate": cmd_escalate, "resolve": cmd_resolve}


def main(argv=None):
    try:
        a = build_parser().parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    ctx = Ctx(a)
    if not ctx.root.is_dir():
        err(f"not a directory: {ctx.root}")
        return 2
    if a.cmd == "walk":
        return cmd_walk(ctx, a, a)
    return COMMANDS[a.cmd](ctx, a)


if __name__ == "__main__":
    sys.exit(main())
