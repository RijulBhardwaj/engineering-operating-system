"""Shared helpers for the validators (stdlib only except PyYAML/jsonschema where imported)."""
import argparse
import pathlib
import sys

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parents[2]


def parser(description):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--root", default=str(DEFAULT_ROOT),
                   help="repository / project root to validate (default: this repo)")
    return p


class Report:
    """Collects errors, prints them, and yields the process exit code."""

    def __init__(self, name):
        self.name = name
        self.errors = []
        self.checked = 0

    def ok(self, n=1):
        self.checked += n

    def error(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def finish(self):
        for e in self.errors:
            print(f"ERROR {e}")
        if self.errors:
            print(f"FAIL {self.name}: {len(self.errors)} error(s), {self.checked} item(s) checked ok")
            return 1
        print(f"PASS {self.name}: {self.checked} item(s) checked")
        return 0


def rel(path, root):
    try:
        return str(pathlib.Path(path).relative_to(root))
    except ValueError:
        return str(path)


def main(fn):
    sys.exit(fn())
