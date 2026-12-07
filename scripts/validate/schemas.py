#!/usr/bin/env python3
"""Validate registries, the project registry, plugin manifests and audit events against schemas/.

 - registry/skills.yaml, registry/tools.yaml entries      -> schemas/registry-entry.schema.json
 - projects/project-registry.yaml entries                 -> schemas/project.schema.json
 - registry/agents.yaml entries                           -> id/file/invoke_when, file must exist
 - registry/mcp-servers.yaml, methodologies.yaml          -> parseable, entries have an id
 - .claude-plugin/plugin.json, marketplace.json           -> inline structural checks (documented plugin fields)
 - observability/audit/*.jsonl lines                      -> schemas/audit-event.schema.json
Needs PyYAML and jsonschema (pip install -r tests/requirements.txt).
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402

try:
    import jsonschema
    import yaml
except ImportError as e:  # pragma: no cover
    print(f"ERROR missing dependency ({e.name}); run: python3 -m pip install -r tests/requirements.txt")
    sys.exit(2)

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load_schema(root, name):
    return json.loads((root / "schemas" / name).read_text())


def check_entries(r, root, relpath, key, schema):
    path = root / relpath
    if not path.is_file():
        return
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as e:
        r.error(relpath, f"invalid YAML: {e}")
        return
    entries = (data or {}).get(key)
    if not isinstance(entries, list):
        r.error(relpath, f"top-level '{key}' list missing")
        return
    validator = jsonschema.Draft7Validator(schema, format_checker=jsonschema.FormatChecker())
    for i, entry in enumerate(entries):
        label = f"{relpath}[{i}]" + (f" ({entry.get('id') or entry.get('project_id')})" if isinstance(entry, dict) else "")
        errs = sorted(validator.iter_errors(entry), key=lambda e: list(e.path))
        if errs:
            for e in errs:
                loc = "/".join(str(x) for x in e.path) or "<entry>"
                r.error(label, f"{loc}: {e.message[:160]}")
        else:
            r.ok()


def check_agents(r, root):
    path = root / "registry" / "agents.yaml"
    if not path.is_file():
        return
    entries = (yaml.safe_load(path.read_text()) or {}).get("agents", [])
    for i, e in enumerate(entries):
        label = f"registry/agents.yaml[{i}]"
        missing = [k for k in ("id", "file", "invoke_when") if not (isinstance(e, dict) and e.get(k))]
        if missing:
            r.error(label, f"missing {missing}")
        elif not (root / e["file"]).is_file():
            r.error(label, f"agent file does not exist: {e['file']}")
        else:
            r.ok()


def check_ids(r, root, relpath, key):
    path = root / relpath
    if not path.is_file():
        return
    try:
        entries = (yaml.safe_load(path.read_text()) or {}).get(key)
    except yaml.YAMLError as e:
        r.error(relpath, f"invalid YAML: {e}")
        return
    if not isinstance(entries, list):
        r.error(relpath, f"top-level '{key}' list missing")
        return
    for i, e in enumerate(entries):
        if isinstance(e, dict) and (e.get("id") or e.get("name")):
            r.ok()
        else:
            r.error(f"{relpath}[{i}]", "entry has no id/name")


def load_json(r, root, relpath):
    path = root / relpath
    if not path.is_file():
        r.error(relpath, "missing")
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as e:
        r.error(relpath, f"invalid JSON: {e}")
        return None


def check_plugin(r, root):
    if not (root / ".claude-plugin").is_dir():
        return
    pj = load_json(r, root, ".claude-plugin/plugin.json")
    if isinstance(pj, dict):
        n = len(r.errors)
        if not isinstance(pj.get("name"), str) or not KEBAB.match(pj.get("name", "")):
            r.error(".claude-plugin/plugin.json", "'name' required, kebab-case")
        for k in ("version", "description", "license", "homepage", "repository"):
            if k in pj and not isinstance(pj[k], str):
                r.error(".claude-plugin/plugin.json", f"'{k}' must be a string")
        if "author" in pj and not (isinstance(pj["author"], dict) and pj["author"].get("name")):
            r.error(".claude-plugin/plugin.json", "'author' must be an object with 'name'")
        if "keywords" in pj and not (isinstance(pj["keywords"], list) and all(isinstance(k, str) for k in pj["keywords"])):
            r.error(".claude-plugin/plugin.json", "'keywords' must be a list of strings")
        for k in ("skills", "agents", "commands", "hooks", "mcpServers"):
            vals = pj.get(k)
            for v in ([vals] if isinstance(vals, str) else vals if isinstance(vals, list) else []):
                if not isinstance(v, str):
                    continue
                if not v.startswith("./"):
                    r.error(".claude-plugin/plugin.json", f"'{k}' path must start with './': {v}")
                elif not (root / v).exists():
                    r.error(".claude-plugin/plugin.json", f"'{k}' path does not exist: {v}")
        if len(r.errors) == n:
            r.ok()
    mj = load_json(r, root, ".claude-plugin/marketplace.json")
    if isinstance(mj, dict):
        n = len(r.errors)
        if not mj.get("name"):
            r.error(".claude-plugin/marketplace.json", "'name' required")
        if not (isinstance(mj.get("owner"), dict) and mj["owner"].get("name")):
            r.error(".claude-plugin/marketplace.json", "'owner.name' required")
        plugins = mj.get("plugins")
        if not isinstance(plugins, list) or not plugins:
            r.error(".claude-plugin/marketplace.json", "'plugins' must be a non-empty list")
        else:
            for i, p in enumerate(plugins):
                if not (isinstance(p, dict) and p.get("name") and p.get("source")):
                    r.error(f".claude-plugin/marketplace.json plugins[{i}]", "needs 'name' and 'source'")
                elif isinstance(p["source"], str) and p["source"].startswith(".") and not (root / p["source"]).exists():
                    r.error(f".claude-plugin/marketplace.json plugins[{i}]", f"source does not exist: {p['source']}")
        if len(r.errors) == n:
            r.ok()


def check_audit(r, root):
    d = root / "observability" / "audit"
    if not d.is_dir() or not (root / "schemas" / "audit-event.schema.json").is_file():
        return
    validator = jsonschema.Draft7Validator(load_schema(root, "audit-event.schema.json"),
                                           format_checker=jsonschema.FormatChecker())
    for f in sorted(d.glob("*.jsonl")):
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError as e:
                r.error(f"{rel(f, root)}:{n}", f"invalid JSON: {e}")
                continue
            errs = list(validator.iter_errors(ev))
            if errs:
                r.error(f"{rel(f, root)}:{n}", errs[0].message[:160])
            else:
                r.ok()


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    r = Report("schemas")
    for relpath, key in (("registry/skills.yaml", "skills"), ("registry/tools.yaml", "tools")):
        if (root / relpath).is_file():
            check_entries(r, root, relpath, key, load_schema(root, "registry-entry.schema.json"))
    if (root / "projects" / "project-registry.yaml").is_file():
        check_entries(r, root, "projects/project-registry.yaml", "projects", load_schema(root, "project.schema.json"))
    check_agents(r, root)
    check_ids(r, root, "registry/mcp-servers.yaml", "mcp_servers")
    check_ids(r, root, "registry/methodologies.yaml", "methodologies")
    check_plugin(r, root)
    check_audit(r, root)
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
