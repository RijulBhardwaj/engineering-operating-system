#!/usr/bin/env python3
"""Lint a review findings file (schemas/review-findings.schema.json) against a git diff.

Checks: schema; each finding's file is in the diff and its line lies in a diff hunk (line 0 =
whole file); every changed file is mentioned by a finding or listed in `files_reviewed`
(docs/eos/** and the findings file itself are excluded); critical/high findings carry a non-empty
`verifier`; no critical/high finding is still `open`; `accepted` needs `waiver_ref`; `fixed` needs
`fix_commit`; a non-empty top-level `residual_risk` string exists.
`verifier`, `files_reviewed`, `residual_risk` are extensions the open schema allows.
Untracked files are not in `git diff BASE` and so cannot be cited.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import DEFAULT_ROOT, EXIT_USAGE, Report, main, parser, rel  # noqa: E402
from _git import GitError, diff_files, diff_text  # noqa: E402

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def hunks(diff):
    """{path: [(start, end)]} new-file line ranges per file."""
    out, cur = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            p = line[4:].strip()
            cur = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
            if cur is not None:
                out.setdefault(cur, [])
        elif line.startswith("--- ") and cur is None:
            continue
        else:
            m = HUNK.match(line)
            if m and cur is not None:
                s, n = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
                out[cur].append((s, s + max(n, 1) - 1))
    return out


def run():
    ap = parser("Lint review findings against a git diff.", project=True)
    ap.add_argument("--findings", default=None, help="findings JSON (default <docs>/review-findings.json)")
    ap.add_argument("--base", default=None, help="git ref to diff against (default: `base` in the file)")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("findings-lint")
    fpath = pathlib.Path(a.findings) if a.findings else pathlib.Path(a.docs) / "review-findings.json"
    where = rel(fpath, root)
    if not fpath.is_file():
        rep.error(where, "findings file not found")
        return rep.finish(a.json)
    try:
        data = json.loads(fpath.read_text(encoding="utf-8"))
    except ValueError as e:
        rep.error(where, f"invalid JSON: {e}")
        return rep.finish(a.json)
    schema_p = next((b / "schemas" / "review-findings.schema.json" for b in (root, DEFAULT_ROOT)
                     if (b / "schemas" / "review-findings.schema.json").is_file()), None)
    if schema_p:
        import jsonschema
        for e in sorted(jsonschema.Draft7Validator(json.loads(schema_p.read_text())).iter_errors(data),
                        key=lambda e: list(e.path)):
            rep.finding("FIND-SCHEMA", "error", where, 0, f"{'/'.join(str(p) for p in e.path) or '(root)'}: {e.message}")
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        return rep.finish(a.json)
    base = a.base or data.get("base")
    if not base:
        print("findings_lint: --base REF is required (or `base` in the findings file)", file=sys.stderr)
        return EXIT_USAGE
    try:
        changed = diff_files(base, root)
        ranges = hunks(diff_text(base, root))
    except GitError as e:
        print(f"findings_lint: git failed: {e}", file=sys.stderr)
        return EXIT_USAGE
    findings = [f for f in data["findings"] if isinstance(f, dict)]
    mentioned = {f.get("file") for f in findings} | set(data.get("files_reviewed") or [])
    for f in findings:
        fid, sev = f.get("id", "?"), f.get("severity")
        path, line = f.get("file"), f.get("line")
        if path not in ranges and path not in changed:
            rep.finding("FIND-NOT-IN-DIFF", "error", where, 0, f"{fid}: file {path} is not in the diff against {base}")
        elif isinstance(line, int) and line > 0 and not any(s <= line <= e for s, e in ranges.get(path, [])):
            rep.finding("FIND-LINE-NOT-IN-DIFF", "error", where, 0, f"{fid}: {path}:{line} is not in a diff hunk")
        if sev in ("critical", "high"):
            if not (isinstance(f.get("verifier"), str) and f["verifier"].strip()):
                rep.finding("FIND-NO-VERIFIER", "error", where, 0, f"{fid}: {sev} finding has no verifier")
            if f.get("status") == "open":
                rep.finding("FIND-OPEN-SEVERE", "error", where, 0, f"{fid}: {sev} finding is still open")
        if f.get("status") == "accepted" and not f.get("waiver_ref"):
            rep.finding("FIND-NO-WAIVER", "error", where, 0, f"{fid}: accepted without waiver_ref")
        if f.get("status") == "fixed" and not f.get("fix_commit"):
            rep.finding("FIND-NO-FIX-COMMIT", "error", where, 0, f"{fid}: fixed without fix_commit")
    me = rel(fpath.resolve(), root)
    for p in changed:
        if p == me or p.startswith("docs/eos/"):
            continue
        if p not in mentioned:
            rep.finding("FIND-UNCOVERED", "error", where, 0, f"changed file {p} is not mentioned by any finding or files_reviewed")
    rr = data.get("residual_risk")
    if not (isinstance(rr, str) and rr.strip()):
        rep.finding("FIND-NO-RESIDUAL", "error", where, 0, "residual_risk statement missing")
    rep.ok(len(findings))
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
