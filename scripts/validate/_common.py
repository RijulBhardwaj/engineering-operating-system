"""Shared helpers for the validators (stdlib only except PyYAML/jsonschema where imported)."""
import argparse
import json
import pathlib
import sys

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parents[2]

# Exit codes (docs/factory/INTERFACES.md section 1).
EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_SKIPPED = 3
EXIT_CAP_ITER = 10
EXIT_REPEAT = 11
EXIT_NO_PROGRESS = 12
EXIT_WALL = 13
EXIT_COST = 14
EXIT_OSCILLATION = 15

SEVERITIES = ("error", "warn")


class _ProjectParser(argparse.ArgumentParser):
    """Resolves the --docs default (<root>/docs/eos) once --root is known."""

    def parse_args(self, args=None, namespace=None):
        ns = super().parse_args(args, namespace)
        if getattr(ns, "docs", None) is None:
            ns.docs = str(pathlib.Path(ns.root) / "docs" / "eos")
        return ns


def parser(description, project=False):
    if not project:
        p = argparse.ArgumentParser(description=description)
        p.add_argument("--root", default=str(DEFAULT_ROOT),
                       help="repository / project root to validate (default: this repo)")
        return p
    p = _ProjectParser(description=description)
    p.add_argument("--root", default=str(pathlib.Path.cwd()),
                   help="project root (default: current directory)")
    p.add_argument("--docs", default=None,
                   help="project docs directory (default: <root>/docs/eos)")
    p.add_argument("--json", action="store_true", help="print a lint-result JSON object")
    return p


class Report:
    """Collects findings, prints them, and yields the process exit code."""

    def __init__(self, name):
        self.name = name
        self.errors = []      # text lines of error-severity findings, as before
        self.findings = []    # dicts {id, severity, path, line, message}
        self.checked = 0
        self.skipped = None   # reason string when skip() was called

    def ok(self, n=1):
        self.checked += n

    def finding(self, id, severity, path, line, message):
        if severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}, got {severity!r}")
        self.findings.append({"id": id, "severity": severity, "path": str(path),
                              "line": int(line or 0), "message": message})
        if severity == "error":
            loc = str(path) if not line else f"{path}:{line}"
            self.errors.append(f"{loc}: {message}" if id == "E" else f"{loc}: [{id}] {message}")

    def error(self, where, msg):
        self.finding("E", "error", where, 0, msg)

    def skip(self, reason):
        self.skipped = reason

    def status(self):
        if self.skipped is not None:
            return "skipped"
        return "failed" if self.errors else "passed"

    def to_json(self):
        out = {"tool": self.name, "status": self.status(), "findings": list(self.findings)}
        if self.skipped is not None:
            out["reason"] = self.skipped
        return out

    def finish(self, json_out=False):
        status = self.status()
        if json_out:
            print(json.dumps(self.to_json(), indent=2))
            if status == "skipped":
                print(f"SKIP {self.name}: {self.skipped}", file=sys.stderr)
            return {"passed": EXIT_OK, "failed": EXIT_FAIL, "skipped": EXIT_SKIPPED}[status]
        if status == "skipped":
            print(f"SKIP {self.name}: {self.skipped}", file=sys.stderr)
            return EXIT_SKIPPED
        for e in self.errors:
            print(f"ERROR {e}")
        for f in self.findings:
            if f["severity"] == "warn":
                loc = f["path"] if not f["line"] else f"{f['path']}:{f['line']}"
                print(f"WARN {loc}: [{f['id']}] {f['message']}")
        if self.errors:
            print(f"FAIL {self.name}: {len(self.errors)} error(s), {self.checked} item(s) checked ok")
            return EXIT_FAIL
        print(f"PASS {self.name}: {self.checked} item(s) checked")
        return EXIT_OK


def rel(path, root):
    try:
        return str(pathlib.Path(path).relative_to(root))
    except ValueError:
        return str(path)


def load_thresholds(root, plugin_root=None):
    """Plugin defaults (policies/factory-thresholds.yaml) overlaid by `thresholds:` from the
    project's docs/eos/project.yaml (or project.yaml). Missing files contribute nothing."""
    import yaml  # lazy: only callers that need thresholds need PyYAML

    def _load(p):
        if not p.is_file():
            return {}
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}

    base = pathlib.Path(plugin_root) if plugin_root else DEFAULT_ROOT
    merged = dict(_load(base / "policies" / "factory-thresholds.yaml"))
    root = pathlib.Path(root)
    for cand in (root / "docs" / "eos" / "project.yaml", root / "project.yaml"):
        if cand.is_file():
            over = _load(cand).get("thresholds")
            if isinstance(over, dict):
                merged.update(over)
            break
    return merged


def main(fn):
    sys.exit(fn())
