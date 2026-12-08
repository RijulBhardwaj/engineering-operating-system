import pytest

from conftest import run, script
from spec_helpers import GOOD, lint, fails

T = "threat_lint"
SPOOF = "- Spoofing: N/A - no identities, the function is a local library call."


def test_good_passes():
    p = run([script("validate/threat_lint.py"), "--root", GOOD, "--docs", GOOD])
    assert p.returncode == 0, p.out


@pytest.mark.parametrize("old,new,ident,frag", [
    (SPOOF, "- Spoofing: ___", "THREAT-STRIDE", "empty"),
    (SPOOF, "- Spoofing: N/A", "THREAT-STRIDE", "without a reason"),
    (SPOOF, "- Spoofing:", "THREAT-STRIDE", "empty"),
    (SPOOF + "\n", "", "THREAT-STRIDE", "missing"),
    ("| Crafted input objects | Type check in validator | Done | |", "| Crafted input objects | | Done | |", "THREAT-STATUS", "no mitigation"),
    ("| Crafted input objects | Type check in validator | Done | |", "| Crafted input objects | Type check | Done/Planned | |", "THREAT-STATUS", "status"),
    ("| Timing side channel | none | Accepted risk | Inputs are not secret |", "| Timing side channel | none | Accepted risk | |", "THREAT-ACCEPTED", "no reason"),
    ("| Crafted input objects | Type check in validator | Done | |", "| | | | |", "THREAT-TABLE", "empty"),
])
def test_rules_fire(tmp_path, old, new, ident, frag):
    fails(lint(T, tmp_path, **{"threat-model.md": (old, new)}), ident, frag)


def test_accepted_reason_inline(tmp_path):
    p = lint(T, tmp_path, **{"threat-model.md": (
        "| Timing side channel | none | Accepted risk | Inputs are not secret |",
        "| Timing side channel | Reason: inputs are not secret | Accepted risk | |")})
    assert p.returncode == 0, p.out


def test_no_threat_table(tmp_path):
    p = lint(T, tmp_path, **{"threat-model.md": ("| Threat | Mitigation | Status | Reason |", "| A | B | C | D |")})
    fails(p, "THREAT-TABLE", "no threats table")


def test_stride_table_form(tmp_path):
    old = "\n".join(l for l in (GOOD / "threat-model.md").read_text().split("\n") if l.startswith("- "))
    new = "| Category | Notes |\n|---|---|\n" + "\n".join(
        f"| {c} | N/A - not applicable because the library has no such surface |" for c in
        ["Spoofing", "Tampering", "Repudiation", "Information disclosure", "Denial of service", "Elevation of privilege"])
    p = lint(T, tmp_path, **{"threat-model.md": (old, new)})
    assert p.returncode == 0, p.out
