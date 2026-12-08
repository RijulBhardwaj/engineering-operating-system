#!/usr/bin/env python3
"""Lint features.json (the task list): schema, unique ids, depends_on, acyclic graph, file
exclusivity between tasks that can run in parallel, REQ trace against the PRD, frozen fields.

--prd FILE        every REQ/NFR in the PRD must be covered by a task; every task REQ must exist in it
--frozen-from REF compare with features.json at git REF: removed tasks and changed frozen fields
                  fail. Frozen fields are the task's `frozen` list, else every field except `passes`.
Red-first (R-B check 3) needs a run of the acceptance command on the unimplemented tree; this lint
only checks that each task has a non-empty `acceptance_cmd` (schema).
"""
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import DEFAULT_ROOT, EXIT_USAGE, Report, main, parser, rel  # noqa: E402
from _md import req_ids  # noqa: E402


def load_schema(root):
    for base in (root, DEFAULT_ROOT):
        p = base / "schemas" / "features.schema.json"
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
    return None


def ancestors(tasks):
    """id -> set of transitive dependencies (ignores unknown ids; cycles handled by caller)."""
    deps = {t["id"]: [d for d in t.get("depends_on", []) if d in tasks] for t in tasks.values()}
    memo = {}

    def go(i, stack):
        if i in memo:
            return memo[i]
        out = set()
        for d in deps[i]:
            if d in stack:
                continue
            out |= {d} | go(d, stack | {i})
        memo[i] = out
        return out
    return {i: go(i, frozenset()) for i in deps}


def find_cycle(tasks):
    state, path = {}, []

    def dfs(i):
        state[i] = 1
        path.append(i)
        for d in tasks[i].get("depends_on", []):
            if d not in tasks:
                continue
            if state.get(d) == 1:
                return path[path.index(d):] + [d]
            if d not in state:
                c = dfs(d)
                if c:
                    return c
        state[i] = 2
        path.pop()
        return None
    for i in tasks:
        if i not in state:
            c = dfs(i)
            if c:
                return c
    return None


def git_show(root, ref, path):
    p = subprocess.run(["git", "-C", str(root), "show", f"{ref}:{path}"], capture_output=True)
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8")


def run():
    ap = parser("Lint features.json task rules.", project=True)
    ap.add_argument("--features", default=None, help="features.json (default <docs>/features.json)")
    ap.add_argument("--prd", default=None, help="PRD.md for the REQ trace")
    ap.add_argument("--frozen-from", default=None, metavar="REF", help="git ref holding the frozen features.json")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("tasks-lint")
    feat = pathlib.Path(a.features) if a.features else pathlib.Path(a.docs) / "features.json"
    where = rel(feat, root)
    if not feat.is_file():
        rep.error(where, "features.json not found")
        return rep.finish(a.json)
    try:
        data = json.loads(feat.read_text(encoding="utf-8"))
    except ValueError as e:
        rep.error(where, f"invalid JSON: {e}")
        return rep.finish(a.json)
    schema = load_schema(root)
    if schema is not None:
        import jsonschema
        for e in sorted(jsonschema.Draft7Validator(schema).iter_errors(data), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in e.path) or "(root)"
            rep.finding("TASK-SCHEMA", "error", where, 0, f"{loc}: {e.message}")
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        return rep.finish(a.json)
    tasks = {}
    for t in data["tasks"]:
        if not isinstance(t, dict) or not isinstance(t.get("id"), str):
            continue
        if t["id"] in tasks:
            rep.finding("TASK-DUP-ID", "error", where, 0, f"duplicate task id {t['id']}")
        tasks[t["id"]] = t
    for t in tasks.values():
        for d in t.get("depends_on", []) or []:
            if d not in tasks:
                rep.finding("TASK-DEP-UNKNOWN", "error", where, 0, f"{t['id']} depends on unknown task {d}")
    cyc = find_cycle(tasks)
    if cyc:
        rep.finding("TASK-CYCLE", "error", where, 0, "dependency cycle: " + " -> ".join(cyc))
    else:
        anc = ancestors(tasks)
        ids = list(tasks)
        for n, i in enumerate(ids):
            for j in ids[n + 1:]:
                if i in anc[j] or j in anc[i]:
                    continue
                shared = set(tasks[i].get("files", [])) & set(tasks[j].get("files", []))
                for f in sorted(shared):
                    rep.finding("TASK-FILE-OVERLAP", "error", where, 0,
                                f"parallel tasks {i} and {j} both own {f}; order them with depends_on or split the file")
    if a.prd:
        prd = pathlib.Path(a.prd)
        if not prd.is_file():
            rep.error(rel(prd, root), "PRD not found")
        else:
            prd_ids = set(req_ids(prd.read_text(encoding="utf-8")))
            covered = {r for t in tasks.values() for r in t.get("reqs", []) or []}
            for r in sorted(prd_ids - covered):
                rep.finding("TASK-ORPHAN-REQ", "error", rel(prd, root), 0, f"{r} is not covered by any task")
            for r in sorted(covered - prd_ids):
                rep.finding("TASK-UNKNOWN-REQ", "error", where, 0, f"task cites {r}, which is not in the PRD")
    if a.frozen_from:
        old_text = git_show(root, a.frozen_from, where)
        if old_text is None:
            rep.error(where, f"cannot read {where} at {a.frozen_from}")
        else:
            try:
                old = {t["id"]: t for t in json.loads(old_text)["tasks"]}
            except (ValueError, KeyError, TypeError):
                rep.error(where, f"{where} at {a.frozen_from} is not a valid features file")
                old = {}
            for i, ot in old.items():
                nt = tasks.get(i)
                if nt is None:
                    rep.finding("TASK-FROZEN", "error", where, 0, f"task {i} removed after freeze")
                    continue
                frozen = ot.get("frozen")
                fields = [k for k in ot if k != "passes"] if frozen is None else frozen
                for k in fields:
                    if ot.get(k) != nt.get(k):
                        rep.finding("TASK-FROZEN", "error", where, 0, f"task {i}: frozen field '{k}' changed")
            for i in sorted(set(tasks) - set(old)):
                rep.finding("TASK-ADDED", "warn", where, 0, f"task {i} added after freeze")
    rep.ok(len(tasks))
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
