"""Packaging: scripts/package/build.sh builds a standalone skill zip and a plugin zip."""
import hashlib
import json
import re
import zipfile

from conftest import REPO, run

FORBIDDEN = re.compile(r"(?i)rijul|DESKTOP-8569|SMNLT-161")


def build(out):
    p = run(["bash", str(REPO / "scripts/package/build.sh"), "--out", str(out)])
    assert p.returncode == 0, p.out
    ver = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["version"]
    return out / f"engineering-os-skill-{ver}.zip", out / f"engineering-os-plugin-{ver}.zip"


def test_skill_zip_layout_and_rewrites(tmp_path):
    skill, _ = build(tmp_path)
    z = zipfile.ZipFile(skill)
    names = set(z.namelist())
    assert all(n.startswith("engineering-os/") for n in names)
    md = z.read("engineering-os/SKILL.md").decode()
    fm = md.split("---")[1]
    assert re.search(r"^name: engineering-os$", fm, re.MULTILINE)
    desc = re.search(r"^description: (.+)$", fm, re.MULTILINE).group(1)
    assert len(desc) <= 1024 and "<" not in desc and ">" not in desc
    assert len(md.splitlines()) < 500
    for ref in set(re.findall(r"\((references/[^)]+\.md)\)", md)):
        assert "engineering-os/" + ref in names, ref
    stages = [n for n in names if n.startswith("engineering-os/references/stages/")]
    assert len(stages) == len(list((REPO / "skills").glob("eos*/SKILL.md")))
    assert "engineering-os/scripts/gate/run.sh" in names
    assert "engineering-os/scripts/hooks/stop_gate.py" in names  # gate fingerprint depends on it
    assert z.getinfo("engineering-os/scripts/gate/run.sh").external_attr >> 16 & 0o111
    for n in names:
        if n.endswith((".md", ".sh", ".py")):
            t = z.read(n).decode()
            assert "CLAUDE_PLUGIN_ROOT" not in t, n
            assert "/engineering-os:" not in t, n
            assert not FORBIDDEN.search(t), n


def test_plugin_zip_has_manifest_agents_hooks(tmp_path):
    _, plugin = build(tmp_path)
    names = set(zipfile.ZipFile(plugin).namelist())
    for need in (".claude-plugin/plugin.json", "hooks/hooks.json", "skills/eos/SKILL.md", "policies/DIGEST.md"):
        assert "engineering-os/" + need in names, need
    agents = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["agents"]
    for a in agents:
        assert "engineering-os/" + a.removeprefix("./") in names, a


def test_build_is_deterministic(tmp_path):
    a = build(tmp_path / "a")
    b = build(tmp_path / "b")
    for x, y in zip(a, b):
        assert hashlib.sha256(x.read_bytes()).digest() == hashlib.sha256(y.read_bytes()).digest()
