"""Small markdown helpers (stdlib; PyYAML only for frontmatter)."""
import re
from collections import namedtuple

Heading = namedtuple("Heading", "level title line")

# Source: docs/research/R-A-discovery-design.md (banned-vague-term lint list).
VAGUE_TERMS = ("fast", "easy", "user-friendly", "scalable", "robust", "secure", "modern",
               "etc", "as needed", "appropriate")

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_REQ = re.compile(r"\b(?:REQ|NFR)-\d+\b")


def _lines_outside_fences(text):
    """Yield (1-based line number, line) skipping fenced code blocks."""
    fence = None
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        m = _FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1) == fence:
                fence = None
            continue
        if fence is None:
            yield n, line


def headings(text):
    """ATX headings outside code fences, in order, as Heading(level, title, line)."""
    out = []
    for n, line in _lines_outside_fences(text):
        m = _HEADING.match(line)
        if m:
            out.append(Heading(len(m.group(1)), m.group(2), n))
    return out


def _cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


_SEP = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")


def tables(text):
    """Pipe tables outside code fences: [{line, header, rows}] (line = header line)."""
    lines = list(_lines_outside_fences(text))
    out, i = [], 0
    while i < len(lines) - 1:
        n, line = lines[i]
        nxt_n, nxt = lines[i + 1]
        if "|" in line and nxt_n == n + 1 and "|" in nxt and "-" in nxt and _SEP.match(nxt):
            header = _cells(line)
            rows, j = [], i + 2
            while j < len(lines) and lines[j][0] == lines[j - 1][0] + 1 \
                    and "|" in lines[j][1] and lines[j][1].strip():
                rows.append(_cells(lines[j][1]))
                j += 1
            out.append({"line": n, "header": header, "rows": rows})
            i = j
        else:
            i += 1
    return out


def req_ids(text):
    """REQ-n and NFR-n ids in order of appearance, duplicates kept (callers detect them)."""
    return _REQ.findall(text)


def vague_terms(text, terms=VAGUE_TERMS):
    """[(term, line)] for each whole-word, case-insensitive vague term outside code fences."""
    pats = [(t, re.compile(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])", re.I)) for t in terms]
    out = []
    for n, line in _lines_outside_fences(text):
        for t, p in pats:
            for _ in p.finditer(line):
                out.append((t, n))
    return out


def frontmatter(text):
    """(dict, body). Empty dict and the whole text when there is no leading --- block.
    Raises ValueError on an unterminated block or non-mapping YAML."""
    import yaml
    t = text.replace("\r\n", "\n")
    if not t.startswith("---\n"):
        return {}, text
    end = re.search(r"^---[ \t]*$", t[4:], re.M)
    if not end:
        raise ValueError("unterminated frontmatter")
    data = yaml.safe_load(t[4:4 + end.start()]) or {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data, t[4 + end.end():].lstrip("\n")


def section(text, title):
    """Body of the first heading whose title equals `title` (case-insensitive), up to the next
    heading of the same or higher level. None when absent."""
    hs = headings(text)
    lines = text.replace("\r\n", "\n").split("\n")
    for i, h in enumerate(hs):
        if h.title.lower() == title.lower():
            stop = len(lines)
            for h2 in hs[i + 1:]:
                if h2.level <= h.level:
                    stop = h2.line - 1
                    break
            return "\n".join(lines[h.line:stop]).strip("\n")
    return None
