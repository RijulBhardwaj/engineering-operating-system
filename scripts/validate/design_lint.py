#!/usr/bin/env python3
"""Lint design.md (default <docs>/design.md or --file F). Rules: policies/architecture-policy.md
ARCH-R5 (text diagrams, title, legend, labelled arrows, names equal) and ARCH-R7 (data model owner,
PII flag, retention; migration rollback note); R-A stage C gate checks 2, 4, 6.

Only Mermaid flowchart/graph blocks are parsed; other diagram languages give a warning (DESIGN-DIAGRAM).
Finding ids: DESIGN-DIAGRAM, DESIGN-TITLE, DESIGN-LEGEND, DESIGN-EDGE, DESIGN-NODE, DESIGN-NAMES,
DESIGN-DATA, DESIGN-PLACEHOLDER. Node type annotations are not checked (not mechanically decidable);
every node must carry a label (its name).
Component names come from level-3 headings under Components, else first table column, else bullets.
Diagram node labels (text before a line break) must equal that set (case and spacing ignored).
Data model: a table with Entity, Owner, PII, Retention columns, or a line starting `N/A` with a reason.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402
from prd_lint import section_range, lines_of  # noqa: E402

_BLOCK = re.compile(r"```\s*(mermaid|plantuml|puml|structurizr|dsl)\s*\n(.*?)```", re.S | re.I)
_NODE = re.compile(r"""(?<![\w-])([A-Za-z_]\w*)\s*(\[\[|\[\(|\(\(|\{\{|\[/|\[|\(|\{|>)\s*"?([^\]\)\}"]*?)"?\s*(\]\]|\)\]|\)\)|\}\}|/\]|\]|\)|\})""")
_EDGE = re.compile(r"""(?:--\s+(?P<l1>[^->|]+?)\s+-->|==\s+(?P<l2>[^=>|]+?)\s+==>|-\.\s+(?P<l3>[^.>|]+?)\s+\.->|(?:<?-{2,}[>xo]?|<?={2,}>?|-\.+-?>)\s*(?:\|(?P<l4>[^|]*)\|)?)""")
_PLACE = re.compile(r"\b(?:TBD|TODO)\b|_{3,}")


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[`*_]", "", s)).strip().lower()


def parse_flow(body):
    """(title, nodes{id: label}, used_ids, unlabeled_edge_lines[(lineno_in_block, text)])."""
    title = None
    fm = re.match(r"\s*---\n(.*?)\n---\n", body, re.S)
    if fm:
        tm = re.search(r"(?m)^\s*title:\s*(\S.*)$", fm.group(1))
        title = tm.group(1) if tm else None
        body = body[fm.end():]
    nodes, used, bad = {}, [], []
    for i, raw in enumerate(body.split("\n")):
        line = raw.strip()
        tm = re.match(r"%%\s*title:\s*(\S.*)", line)
        if tm:
            title = title or tm.group(1)
        if not line or line.startswith("%%") or re.match(r"(?i)^(flowchart|graph|subgraph|end|direction|classDef|class|style|linkStyle|click)\b", line):
            continue
        for stmt in line.split(";"):
            for m in _NODE.finditer(stmt):
                nodes.setdefault(m.group(1), re.split(r"<br\s*/?>|\\n", m.group(3))[0].strip())
            plain = _NODE.sub(lambda m: m.group(1), stmt)
            plain = re.sub(r":::\w+", "", plain)
            parts = list(_EDGE.finditer(plain))
            if not parts:
                ids = re.findall(r"[A-Za-z_]\w*", plain)
                used.extend(ids[:1])
                continue
            for e in parts:
                label = next((e.group(k) for k in ("l1", "l2", "l3", "l4") if e.group(k) is not None), None)
                if label is None or not label.strip():
                    bad.append((i, stmt.strip()))
            used.extend(re.findall(r"[A-Za-z_]\w*", _EDGE.sub(" ", plain)))
    return title, nodes, used, bad


def components(text):
    sec = section_range(text, lambda t: t == "components")
    if not sec:
        return None
    _, a, b = sec
    ls = lines_of(text)
    hs = [h for h in _md.headings(text) if a <= h.line <= b and h.level >= 3]
    if hs:
        return {norm(h.title) for h in hs}
    tabs = [t for t in _md.tables(text) if a <= t["line"] <= b]
    if tabs:
        return {norm(r[0]) for t in tabs for r in t["rows"] if r and r[0].strip()}
    out = set()
    for i in range(a, b + 1):
        m = re.match(r"^\s*[-*+]\s+\**([^:*\n]+?)\**\s*(?::|\s-\s|$)", ls[i - 1])
        if m:
            out.add(norm(m.group(1)))
    return out


def lint_design(text, path, rep):
    ls = lines_of(text)
    fence = None
    for n, line in enumerate(ls, 1):
        m = re.match(r"^\s*(```|~~~)", line)
        if m:
            fence = None if fence == m.group(1) else (fence or m.group(1))
            continue
        if not fence and _PLACE.search(re.sub(r"`[^`]*`", "", line)):
            rep.finding("DESIGN-PLACEHOLDER", "error", path, n, "placeholder left in the design")
    blocks = list(_BLOCK.finditer(text))
    if not blocks:
        rep.finding("DESIGN-DIAGRAM", "error", path, 0, "ARCH-R5: no text diagram (Mermaid, PlantUML or Structurizr block)")
    labels = set()
    parsed = False
    for bm in blocks:
        start = text[:bm.start()].count("\n") + 2
        kind, body = bm.group(1).lower(), bm.group(2)
        if kind != "mermaid" or not re.search(r"(?m)^\s*(?:---\n.*?\n---\s*\n)?\s*(flowchart|graph)\b", body, re.S):
            rep.finding("DESIGN-DIAGRAM", "warn", path, start, f"{kind} diagram is not parsed by this lint")
            continue
        parsed = True
        title, nodes, used, bad = parse_flow(body)
        if not title:
            rep.finding("DESIGN-TITLE", "error", path, start, "ARCH-R5: diagram has no title (front matter `title:`)")
        if not re.search(r"(?i)\blegend\b", text):
            rep.finding("DESIGN-LEGEND", "error", path, start, "ARCH-R5: diagram has no legend")
        for off, stmt in bad:
            rep.finding("DESIGN-EDGE", "error", path, start + off + 1, f"ARCH-R5: unlabelled arrow in '{stmt}'")
        for i in sorted(set(used)):
            if i not in nodes:
                rep.finding("DESIGN-NODE", "error", path, start, f"ARCH-R5: diagram element '{i}' has no name (declare it as {i}[\"Name\"])")
        for i, lab in nodes.items():
            if not lab:
                rep.finding("DESIGN-NODE", "error", path, start, f"ARCH-R5: diagram element '{i}' has an empty name")
        labels |= {norm(v) for v in nodes.values() if v}
        rep.ok()
    comps = components(text)
    if comps is None:
        rep.finding("DESIGN-NAMES", "error", path, 0, "ARCH-R5: no Components section to compare with the diagram")
    elif parsed:
        for n in sorted(labels - comps):
            rep.finding("DESIGN-NAMES", "error", path, 0, f"ARCH-R5: diagram node '{n}' is not a component in design.md")
        for n in sorted(comps - labels):
            rep.finding("DESIGN-NAMES", "error", path, 0, f"ARCH-R5: component '{n}' is not a node in the diagram")
        if labels == comps:
            rep.ok()
    # Data model
    dm = section_range(text, lambda t: "data model" in t)
    if not dm:
        rep.finding("DESIGN-DATA", "error", path, 0, "ARCH-R7: no Data model section (write 'N/A: reason' if none)")
        return
    body = "\n".join(ls[dm[1] - 1:dm[2]])
    tabs = [t for t in _md.tables(text) if dm[1] <= t["line"] <= dm[2]]
    ent = [t for t in tabs if any(re.search(r"entity|table", h.lower()) for h in t["header"])]
    if ent:
        for t in ent:
            hdr = [h.lower() for h in t["header"]]
            idx = {k: next((i for i, h in enumerate(hdr) if k in h), None) for k in ("owner", "pii", "retention")}
            for k, v in idx.items():
                if v is None:
                    rep.finding("DESIGN-DATA", "error", path, t["line"], f"ARCH-R7: data model table has no {k} column")
            if None in idx.values():
                continue
            for k, row in enumerate(t["rows"]):
                for key, i in idx.items():
                    if i >= len(row) or not row[i].strip():
                        rep.finding("DESIGN-DATA", "error", path, t["line"] + 2 + k,
                                    f"ARCH-R7: entity '{row[0] if row else '?'}' has no {key.upper() if key == 'pii' else key}")
                rep.ok()
    elif not re.search(r"(?im)^\s*n/?a\b[:\s\-]+\S{3,}", body):
        rep.finding("DESIGN-DATA", "error", path, dm[0].line, "ARCH-R7: data model has no entity table (Entity, Owner, PII, Retention) or N/A reason")
    if re.search(r"(?i)\bmigrat", body) and not re.search(r"(?i)\bno migration|rollback|roll back|forward-fix|forward fix", body):
        rep.finding("DESIGN-DATA", "error", path, dm[0].line, "ARCH-R7: migration mentioned without a rollback or forward-fix note")


def main():
    p = parser("Lint design.md against policies/architecture-policy.md", project=True)
    p.add_argument("--file", help="default <docs>/design.md")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    f = pathlib.Path(a.file) if a.file else pathlib.Path(a.docs) / "design.md"
    rep = Report("design_lint")
    if not f.is_file():
        rep.finding("E", "error", str(f), 0, "design file not found")
    else:
        lint_design(f.read_text(encoding="utf-8"), rel(f.resolve(), root.resolve()), rep)
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
