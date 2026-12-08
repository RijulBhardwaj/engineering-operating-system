#!/usr/bin/env python3
"""Check that relative markdown links and image paths resolve to files or directories.

External URLs, mailto: and pure #anchors are skipped; fenced code and inline code are ignored.
Vendored upstream content (harness/skills, harness/video-generation/_eval), the Obsidian
vault under knowledge/ (wikilinks) and dot-directories other than .claude are not scanned.
"""
import pathlib
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402

SKIP_PARTS = {".git", "node_modules", ".venv", "__pycache__", "venv"}
SKIP_PREFIXES = ("packaging/skill/",  # links resolve inside the built zip; tests/test_package.py checks them
                 "harness/skills/", "harness/video-generation/_eval/", "knowledge/", "tests/fixtures/",
                 ".claude/checkpoints/")
LINK = re.compile(r"!?\[[^\]]*\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE = re.compile(r"`[^`\n]*`")


def md_files(root):
    for p in sorted(root.rglob("*.md")):
        parts = p.relative_to(root).parts
        if any(x in SKIP_PARTS for x in parts):
            continue
        if parts[0].startswith(".") and parts[0] != ".claude":
            continue
        rp = "/".join(parts)
        if rp.startswith(SKIP_PREFIXES):
            continue
        yield p


def targets(text):
    in_fence = False
    for n, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in LINK.finditer(INLINE.sub("", line)):
            yield n, m.group(1).strip("<>")


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root).resolve()
    r = Report("links")
    for f in md_files(root):
        for n, t in targets(f.read_text(errors="replace")):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) or t.startswith("#"):
                continue
            path = unquote(re.split(r"[#?]", t, maxsplit=1)[0])
            if not path:
                continue
            dest = (root / path.lstrip("/")) if path.startswith("/") else (f.parent / path)
            if dest.exists():
                r.ok()
            else:
                r.error(f"{rel(f, root)}:{n}", f"broken link -> {t}")
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
