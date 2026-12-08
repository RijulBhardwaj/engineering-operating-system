import sys

from conftest import run, script, write

RULE = """groups:
- name: g
  rules:
  - alert: {name}
    expr: {expr}
    for: 5m
    labels: {{severity: {sev}}}
    annotations: {{summary: s{rb}}}
"""


def lint(tmp_path, name="HighErrors", expr='sum(rate(http_requests_total{code=~"5.."}[5m])) > 1', sev="page",
         rb=", runbook_url: https://example.com/rb"):
    f = write(tmp_path / "alerts" / "a.yml", RULE.format(name=name, expr=expr, sev=sev, rb=rb))
    return run([sys.executable, script("validate/alerts.py"), "--root", tmp_path])


def test_good(tmp_path):
    assert lint(tmp_path).returncode == 0


def test_page_without_runbook(tmp_path):
    p = lint(tmp_path, rb="")
    assert p.returncode == 1 and "no runbook_url" in p.out


def test_runbook_path_must_exist(tmp_path):
    assert lint(tmp_path, rb=", runbook_url: docs/rb.md").returncode == 1
    write(tmp_path / "docs" / "rb.md", "x")
    assert lint(tmp_path, rb=", runbook_url: docs/rb.md").returncode == 0


def test_cpu_only_page(tmp_path):
    p = lint(tmp_path, expr="avg(node_cpu_seconds_total) > 0.9")
    assert p.returncode == 1 and "resource metric only" in p.out


def test_cpu_ticket_only_warns(tmp_path):
    p = lint(tmp_path, expr="avg(node_cpu_seconds_total) > 0.9", sev="ticket", rb="")
    assert p.returncode == 0 and "WARN" in p.out


def test_unbalanced_and_invalid_yaml(tmp_path):
    assert "unbalanced" in lint(tmp_path, expr="'sum(rate(x[5m])'").out
    write(tmp_path / "alerts" / "b.yml", "groups: [\n")
    assert "invalid YAML" in run([sys.executable, script("validate/alerts.py"), "--root", tmp_path]).out


def test_no_files_passes(tmp_path):
    assert run([sys.executable, script("validate/alerts.py"), "--root", tmp_path]).returncode == 0
