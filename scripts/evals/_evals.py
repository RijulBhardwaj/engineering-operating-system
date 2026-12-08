"""Shared helpers for the offline eval layer: front matter, case discovery, baseline loading."""
import json
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import DEFAULT_ROOT  # noqa: E402,F401

CASE_RE = re.compile(r"^(\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*$")
FM_RE = re.compile(r"\A---\n(.*?)\n---[ \t]*\n?(.*)\Z", re.S)
GRADER_TYPES = {"regex": "mechanical", "tool_used": "mechanical", "file_exists": "mechanical", "llm": "rubric"}


def split_front_matter(text):
    """Return (dict, body). Raises ValueError when there is no valid YAML mapping front matter."""
    m = FM_RE.match(text.replace("\r\n", "\n"))
    if not m:
        raise ValueError("no front matter block")
    try:
        meta = yaml.safe_load(m.group(1)) if m.group(1).strip() else {}
    except yaml.YAMLError as e:
        raise ValueError(f"front matter is not valid YAML: {e}")
    if not isinstance(meta, dict):
        raise ValueError("front matter is not a mapping")
    return meta, m.group(2)


def case_dirs(evals_dir):
    d = pathlib.Path(evals_dir)
    return sorted(p for p in d.iterdir() if p.is_dir() and p.name != "fixtures") if d.is_dir() else []


def load_baseline(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
