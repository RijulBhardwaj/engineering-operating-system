#!/usr/bin/env python3
"""Lint ADRs (default <docs>/adr/ADR-*.md, or --file F). Rules: policies/architecture-policy.md
ARCH-R2, ARCH-R3, ARCH-R4; R-A stage C gate check 1.

Conventions (proposals): `**Status:** <one value>`; `**Approver:**` required when Accepted;
sections named Context, Decision drivers, Alternatives considered (table with a reason column such as
"Rejected because", or bullets containing "rejected"), Decision, Consequences (at least one negative
point), Confirmation (heading or `Confirmation:` line). A REQ-n, NFR-n or ASR-n reference anywhere.
Topic of an ADR = `**Topic:**` line, else its normalised title. Supersession: `Superseded by ADR-n`
status must point at an existing ADR; `**Supersedes:** ADR-n` must be matched by that ADR's status.
Cross-ADR checks use the ADR-*.md files next to each linted file.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402
from prd_lint import section_range, lines_of  # noqa: E402

STATUSES = ("proposed", "accepted", "rejected", "deprecated")
_PLACE = re.compile(r"\b(?:TBD|TODO)\b|_{3,}|\bNNNN\b")


def _field(text, name):
    m = re.search(rf"(?im)^\W*{name}\W*:\**\s*(.*\S)\s*$", text)
    return m.group(1).strip() if m else None


def parse_adr(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    hs = _md.headings(text)
    title = hs[0].title if hs else ""
    status_raw = _field(text, "status") or ""
    sm = re.match(r"(?i)^(\w+)(?:\s+by\s+(ADR-\d+))?", status_raw)
    status = sm.group(1).lower() if sm else ""
    return {"path": pathlib.Path(path), "text": text, "title": title, "status_raw": status_raw,
            "status": status, "superseded_by": sm.group(2) if sm and sm.group(2) else None,
            "id": (re.match(r"(ADR-\d+)", title) or re.match(r"(ADR-\d+)", pathlib.Path(path).name) or [None, None])[1],
            "topic": re.sub(r"[^a-z0-9]+", " ", (_field(text, "topic") or re.sub(r"^ADR-\d+\W*", "", title)).lower()).strip()}


def lint_one(adr, rep, shown, siblings):
    text, p = adr["text"], shown
    # Status
    raw = adr["status_raw"]
    if not raw:
        rep.finding("ARCH-R3", "error", p, 0, "ARCH-R3: no Status line")
    elif "|" in raw or not (adr["status"] in STATUSES or adr["status"] == "superseded"):
        rep.finding("ARCH-R3", "error", p, 0, f"ARCH-R3: Status must be a single valid value, got '{raw}'")
    elif adr["status"] == "superseded" and not adr["superseded_by"]:
        rep.finding("ARCH-R3", "error", p, 0, "ARCH-R3: 'Superseded' status must name the replacing ADR")
    else:
        rep.ok()
    for n, line in enumerate(lines_of(text), 1):
        m = _PLACE.search(re.sub(r"`[^`]*`", "", line))
        if m and not re.match(r"^# ADR-NNNN", line):
            rep.finding("ADR-PLACEHOLDER", "error", p, n, f"placeholder '{m.group(0)}' left in the ADR")
    # Required sections
    def has(pat):
        return section_range(text, lambda t: re.search(pat, t))
    for name, pat in (("Context", r"context"), ("Decision drivers", r"driver"),
                      ("Alternatives considered", r"alternatives|options"), ("Decision", r"^decision$"),
                      ("Consequences", r"consequences")):
        s = has(pat)
        if not s:
            rep.finding("ARCH-R2", "error", p, 0, f"ARCH-R2: missing section '{name}'")
        elif not any(lines_of(text)[i - 1].strip() for i in range(s[1], s[2] + 1)):
            rep.finding("ARCH-R2", "error", p, s[0].line, f"ARCH-R2: section '{name}' is empty")
        else:
            rep.ok()
    # Confirmation
    conf = has(r"confirmation")
    cm = re.search(r"(?im)^\W*confirmation\W*:\**\s*\S", text)
    if not (conf and any(lines_of(text)[i - 1].strip() for i in range(conf[1], conf[2] + 1))) and not cm:
        rep.finding("ARCH-R2", "error", p, 0, "ARCH-R2: no Confirmation (how compliance will be verified)")
    # Options
    alt = has(r"alternatives|options")
    if alt:
        tabs = [t for t in _md.tables(text) if alt[1] <= t["line"] <= alt[2]]
        if tabs:
            t = tabs[0]
            hdr = [h.lower() for h in t["header"]]
            ri = next((i for i, h in enumerate(hdr) if re.search(r"reject|why not|reason", h)), None)
            n = len(t["rows"])
            reasons = sum(1 for r in t["rows"] if ri is not None and ri < len(r) and r[ri].strip())
            if n < 2:
                rep.finding("ARCH-R2", "error", p, t["line"], f"ARCH-R2: {n} option(s), at least two required")
            elif ri is None or reasons < n - 1:
                rep.finding("ARCH-R2", "error", p, t["line"],
                            "ARCH-R2: options lack rejection reasons (column 'Rejected because'; "
                            "only the chosen option may be blank)")
            else:
                rep.ok()
        else:
            items = [l for i in range(alt[1], alt[2] + 1) for l in [lines_of(text)[i - 1]]
                     if re.match(r"^\s*[-*+]\s+\S", l)]
            rejected = [l for l in items if re.search(r"(?i)reject", l)]
            if len(items) < 2 or len(rejected) < len(items) - 1:
                rep.finding("ARCH-R2", "error", p, alt[0].line,
                            "ARCH-R2: need at least two options, each but the chosen with a 'rejected' reason")
            else:
                rep.ok()
    # Consequences: one negative
    cons = has(r"consequences")
    if cons:
        body = "\n".join(lines_of(text)[cons[1] - 1:cons[2]])
        if not re.search(r"(?i)\b(bad|negative|cost|downside|drawback|risk|trade-?off|worse|harder|slower|cons?)\b", body):
            rep.finding("ARCH-R2", "error", p, cons[0].line,
                        "ARCH-R2: consequences list no negative consequence")
    # Requirement link, approver
    if not re.search(r"\b(?:REQ|NFR|ASR)-\d+\b", text):
        rep.finding("ARCH-R3", "error", p, 0, "ARCH-R3: ADR links no REQ, NFR or ASR")
    if adr["status"] == "accepted":
        ap = _field(text, "approver") or _field(text, "approved by")
        if not ap or _PLACE.search(ap) or ap.startswith("<"):
            rep.finding("ARCH-R3", "error", p, 0, "ARCH-R3: Accepted ADR names no human approver")
        else:
            au = _field(text, "author")
            if au and au.lower() == ap.lower():
                rep.finding("ARCH-R4", "error", p, 0, "ARCH-R4: the author may not approve their own ADR")
    # Supersession
    if adr["superseded_by"]:
        tgt = siblings.get(adr["superseded_by"])
        if not tgt:
            rep.finding("ARCH-R3", "error", p, 0, f"ARCH-R3: superseding {adr['superseded_by']} not found")
    sup = _field(text, "supersedes")
    for sid in re.findall(r"ADR-\d+", sup or ""):
        old = siblings.get(sid)
        if not old:
            rep.finding("ARCH-R3", "error", p, 0, f"ARCH-R3: superseded {sid} not found")
        elif old["superseded_by"] != adr["id"]:
            rep.finding("ARCH-R3", "error", p, 0,
                        f"ARCH-R3: {sid} status must read 'Superseded by {adr['id']}'")


def main():
    p = parser("Lint ADRs against policies/architecture-policy.md", project=True)
    p.add_argument("--file", help="one ADR file (default: every <docs>/adr/ADR-*.md)")
    a = p.parse_args()
    root, docs = pathlib.Path(a.root), pathlib.Path(a.docs)
    rep = Report("adr_lint")

    def shown(p_):
        return rel(p_.resolve(), root.resolve())
    if a.file:
        targets = [pathlib.Path(a.file)]
        if not targets[0].is_file():
            rep.finding("E", "error", str(targets[0]), 0, "ADR file not found")
            sys.exit(rep.finish(a.json))
    else:
        targets = sorted((docs / "adr").glob("ADR-*.md"))
        if not targets:
            rep.finding("E", "error", rel((docs / "adr").resolve(), root.resolve()), 0, "no ADR-*.md files found")
            sys.exit(rep.finish(a.json))
    dirs = {t.resolve().parent for t in targets}
    parsed = {}
    for d in dirs:
        for f in sorted(d.glob("ADR-*.md")):
            parsed[f.resolve()] = parse_adr(f)
    siblings = {v["id"]: v for v in parsed.values() if v["id"]}
    for t in targets:
        lint_one(parsed[t.resolve()], rep, shown(t), siblings)
    # Two Accepted ADRs on the same topic.
    tset = {t.resolve() for t in targets}
    byt = {}
    for f, v in parsed.items():
        if v["status"] == "accepted" and v["topic"]:
            byt.setdefault((f.parent, v["topic"]), []).append(f)
    for fs in byt.values():
        if len(fs) > 1 and any(f in tset for f in fs):
            names = ", ".join(f.name for f in fs)
            rep.finding("ARCH-R3", "error", shown(sorted(fs)[0]), 0,
                        f"ARCH-R3: two Accepted ADRs cover the same topic ({names}); supersede one")
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
