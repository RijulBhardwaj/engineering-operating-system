#!/usr/bin/env python3
"""Lint registry/skill-map.yaml (the job -> skill map the skill-router skill reads).

Rules:
- top-level keys schema_version, updated, entries, jobs, gaps; enums for kind, status, verified, role
- entry ids unique; `repo:` sources exist; `registry:<file>#<id>` sources name a real registry entry
- every skills/<name>/SKILL.md in this repo has an entry with that id
- every installed entry in registry/skills.yaml, and every installed Claude plugin or skill in
  registry/tools.yaml, is covered by an entry whose source points at it
- every job has exactly one primary; primary, fallback and never_stack refer to known entries, or
  to `entry:feature` where the entry lists that feature; a primary is never removed or disabled,
  and a job never names the same item twice
- a feature's jobs are known jobs or gap jobs; gaps have job, note and since
Exit 0 pass, 1 fail, 3 skipped (no registry/skill-map.yaml).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser  # noqa: E402

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERROR missing dependency (yaml); run: python3 -m pip install -r tests/requirements.txt")
    sys.exit(2)

MAP = "registry/skill-map.yaml"
KINDS = {"skill", "plugin", "mcp", "cli", "rule", "builtin"}
STATUSES = {"enabled", "disabled", "registered-not-authed", "candidate", "removed"}
VERIFIED = {"repo", "registry", "official-source", "pc-unverified"}
ROLES = {"primary", "fallback", "avoid"}
SOURCE_PREFIXES = ("repo:", "registry:", "official:", "plan:", "builtin:")
CLAUDE_TOOL_HINTS = ("plugin", "skill")


def registry_ids(root, fname, key):
    path = root / "registry" / fname
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    return {e["id"]: e for e in data.get(key) or [] if isinstance(e, dict) and "id" in e}


def main():
    a = parser(__doc__.splitlines()[0]).parse_args()
    root = pathlib.Path(a.root)
    r = Report("skill-map-lint")
    path = root / MAP
    if not path.is_file():
        r.skip(f"{MAP} not present")
        return r.finish()
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as e:
        r.error(MAP, f"YAML parse error: {e}")
        return r.finish()
    if not isinstance(data, dict):
        r.error(MAP, "top level must be a mapping")
        return r.finish()
    for k in ("schema_version", "updated", "entries", "jobs", "gaps"):
        if k not in data:
            r.error(MAP, f"missing top-level key {k!r}")
    entries = data.get("entries") or []
    jobs = data.get("jobs") or []
    gaps = data.get("gaps") or []

    regs = {"skills.yaml": registry_ids(root, "skills.yaml", "skills"),
            "tools.yaml": registry_ids(root, "tools.yaml", "tools")}

    by_id, covered = {}, set()
    for i, e in enumerate(entries):
        where = f"{MAP} entries[{i}]"
        if not isinstance(e, dict) or "id" not in e:
            r.error(where, "entry must be a mapping with an id")
            continue
        eid = e["id"]
        where = f"{MAP} entry {eid}"
        if eid in by_id:
            r.error(where, "duplicate entry id")
        by_id[eid] = e
        for field, allowed in (("kind", KINDS), ("status", STATUSES), ("verified", VERIFIED)):
            if e.get(field) not in allowed:
                r.error(where, f"{field} {e.get(field)!r} not in {sorted(allowed)}")
        src = str(e.get("source", ""))
        if not src.startswith(SOURCE_PREFIXES):
            r.error(where, f"source {src!r} must start with one of {SOURCE_PREFIXES}")
        elif src.startswith("repo:"):
            if not (root / src[5:]).exists():
                r.error(where, f"source file {src[5:]} does not exist")
        elif src.startswith("registry:"):
            fname, _, rid = src[9:].partition("#")
            if fname not in regs or rid not in regs[fname]:
                r.error(where, f"source {src} names no entry in registry/{fname}")
            else:
                covered.add((fname, rid))
        for j, f in enumerate(e.get("features") or []):
            fw = f"{where} features[{j}]"
            if not isinstance(f, dict) or not f.get("name"):
                r.error(fw, "feature must be a mapping with a name")
                continue
            if f.get("role") not in ROLES:
                r.error(fw, f"role {f.get('role')!r} not in {sorted(ROLES)}")
            if f.get("verified", e.get("verified")) not in VERIFIED:
                r.error(fw, f"verified {f.get('verified')!r} not in {sorted(VERIFIED)}")
        r.ok()

    # Every plugin skill in this repo is mapped.
    sk = root / "skills"
    if sk.is_dir():
        for p in sorted(sk.glob("*/SKILL.md")):
            name = p.parent.name
            if name not in by_id:
                r.error(MAP, f"skills/{name} has no map entry")
            else:
                r.ok()

    # Every installed registry item is mapped.
    for rid, e in regs["skills.yaml"].items():
        if e.get("installation_status") == "installed" and ("skills.yaml", rid) not in covered:
            r.error(MAP, f"registry/skills.yaml#{rid} is installed but has no map entry")
    for rid, e in regs["tools.yaml"].items():
        cat = str(e.get("category", "")).lower()
        if e.get("installation_status") == "installed" and any(h in cat for h in CLAUDE_TOOL_HINTS) \
                and ("tools.yaml", rid) not in covered and ("skills.yaml", rid) not in covered:
            r.error(MAP, f"registry/tools.yaml#{rid} is an installed Claude plugin or skill with no map entry")

    gap_jobs = {g.get("job") for g in gaps if isinstance(g, dict)}

    def resolve(ref):
        eid, _, feat = str(ref).partition(":")
        e = by_id.get(eid)
        if e is None:
            return None, f"unknown entry {eid!r}"
        if feat and feat not in {f.get("name") for f in e.get("features") or [] if isinstance(f, dict)}:
            return None, f"entry {eid!r} lists no feature {feat!r}"
        return e, None

    seen_jobs = set()
    for j in jobs:
        if not isinstance(j, dict) or not j.get("id"):
            r.error(MAP, "job must be a mapping with an id")
            continue
        where = f"{MAP} job {j['id']}"
        if j["id"] in seen_jobs:
            r.error(where, "duplicate job id")
        seen_jobs.add(j["id"])
        if not j.get("title"):
            r.error(where, "missing title")
        prim = j.get("primary")
        if not prim or isinstance(prim, list):
            r.error(where, "needs exactly one primary")
        else:
            e, err = resolve(prim)
            if err:
                r.error(where, f"primary: {err}")
            elif e.get("status") in ("removed", "disabled"):
                r.error(where, f"primary {prim!r} is {e.get('status')}")
        refs = [prim] if prim and not isinstance(prim, list) else []
        for k in ("fallback", "never_stack"):
            v = j.get(k) or []
            if not isinstance(v, list):
                r.error(where, f"{k} must be a list")
                continue
            for ref in v:
                _, err = resolve(ref)
                if err:
                    r.error(where, f"{k}: {err}")
                refs.append(ref)
        dup = {x for x in refs if refs.count(x) > 1}
        if dup:
            r.error(where, f"names the same item twice: {sorted(dup)}")
        r.ok()

    for e in by_id.values():
        for f in e.get("features") or []:
            if not isinstance(f, dict):
                continue
            for jid in f.get("jobs") or []:
                if jid not in seen_jobs and jid not in gap_jobs:
                    r.error(f"{MAP} entry {e['id']} feature {f.get('name')}", f"unknown job {jid!r}")

    for i, g in enumerate(gaps):
        if not isinstance(g, dict) or not all(g.get(k) for k in ("job", "note", "since")):
            r.error(f"{MAP} gaps[{i}]", "gap needs job, note and since")
        else:
            r.ok()
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
