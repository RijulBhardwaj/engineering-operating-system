"""Wave 3C: every ship and ops template, filled with sample values, passes its Wave 2 validator;
the unfilled template and one-line mutations of the filled one fail it (G-053, G-054, G-055, G-056, G-057, G-062)."""
import json
import pathlib
import re
import shutil
import sys

import pytest

from conftest import REPO, run, script, write

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from test_release import project, ship  # noqa: E402,F401  (fixture and helper: a green project for ship-check)

T = REPO / "templates"
PY = sys.executable
TOKEN = re.compile(r"<([a-z][a-z0-9_]*)>")


def tpl(rel):
    return (T / rel).read_text(encoding="utf-8")


def keys(text):
    return sorted(set(TOKEN.findall(text)))


def fill(text, values):
    """Replace every <key>; a key without a sample value fails the test, so templates cannot grow unchecked slots."""
    missing = [k for k in keys(text) if k not in values]
    assert not missing, f"no sample value for placeholders: {missing}"
    return TOKEN.sub(lambda m: values[m.group(1)], text)


def sub(text, old, new):
    assert old in text, f"mutation target not found: {old!r}"
    return text.replace(old, new, 1)


# ---------------------------------------------------------------- postmortem

PM = dict(incident_name="Checkout 500s after v1.1.0", detected="2026-03-01T14:05:00Z", mitigated="2026-03-01T14:40:00Z",
          resolved="2026-03-01T16:10:00Z", trigger="on-call rollback and user-visible degradation beyond threshold",
          severity="SEV2", release="1.1.0", author="alice", reviewer="bob",
          summary="A config default shipped in 1.1.0 exhausted the connection pool.",
          time_1="2026-03-01T14:05:00Z", event_1="Alert fired for the error ratio.",
          root_cause="The pool size default was lowered and no test or canary exercised peak load.",
          impact="About 8 percent of checkout requests failed for 35 minutes.",
          went_well="Rollback took five minutes.", went_wrong="The runbook was missing.",
          action_1="Add a load test for pool exhaustion", owner_1="alice", due_1="2026-03-15", issue_1="#42")


def pm_run(tmp_path, text):
    f = write(tmp_path / "docs" / "eos" / "postmortem.md", text)
    return run([sys.executable, script("validate/postmortem.py"), "--root", tmp_path, "--file", f])


def test_postmortem_filled_passes(tmp_path):
    p = pm_run(tmp_path, fill(tpl("postmortem/postmortem-template.md"), PM))
    assert p.returncode == 0, p.out
    assert "WARN" not in p.out


def test_postmortem_unfilled_fails(tmp_path):
    p = pm_run(tmp_path, tpl("postmortem/postmortem-template.md"))
    assert p.returncode == 1 and "timestamp" in p.out


@pytest.mark.parametrize("old,new,frag", [
    ("**Reviewer:** bob", "**Reviewer:** alice", "reviewer is the author"),
    ("**Detected:** 2026-03-01T14:05:00Z\n", "", "missing detected"),
    ("**Mitigated:** 2026-03-01T14:40:00Z", "**Mitigated:** 2026-03-01T13:00:00Z", "before detected"),
    ("**Trigger:** on-call rollback and user-visible degradation beyond threshold\n", "", "missing trigger"),
    ("| Add a load test for pool exhaustion | alice | 2026-03-15 | #42 |",
     "| Add a load test for pool exhaustion |  | 2026-03-15 | #42 |", "without owner"),
    ("| 2026-03-15 |", "| soon |", "due date"),
    ("## Root cause", "## Cause", "missing section"),
])
def test_postmortem_mutations_fail(tmp_path, old, new, frag):
    text = sub(fill(tpl("postmortem/postmortem-template.md"), PM), old, new)
    p = pm_run(tmp_path, text)
    assert p.returncode == 1 and frag in p.out, p.out


# ---------------------------------------------------------------- changelog and release notes

CL = dict(version="1.1.0", date="2026-02-01", added="Median helper.", changed="Docs layout.", fixed="Off-by-one in range.")


def cl_run(tmp_path, text):
    f = write(tmp_path / "CHANGELOG.md", text)
    return run([sys.executable, script("validate/changelog.py"), "--root", tmp_path, "--file", f, "--version", "1.1.0"])


def test_changelog_filled_passes(tmp_path):
    p = cl_run(tmp_path, fill(tpl("release/changelog-template.md"), CL))
    assert p.returncode == 0, p.out


def test_changelog_unfilled_fails(tmp_path):
    assert cl_run(tmp_path, tpl("release/changelog-template.md")).returncode == 1


@pytest.mark.parametrize("old,new", [
    ("### Added", "### Misc"),
    ("## [1.1.0] - 2026-02-01", "## 1.1.0 (2026-02-01)"),
    ("## [1.1.0] - 2026-02-01", "## [1.1.0] - 2026-13-45"),
])
def test_changelog_mutations_fail(tmp_path, old, new):
    p = cl_run(tmp_path, sub(fill(tpl("release/changelog-template.md"), CL), old, new))
    assert p.returncode == 1, p.out


def test_changelog_major_needs_migration_notes(tmp_path):
    two = fill(tpl("release/changelog-template.md"), {**CL, "version": "2.0.0"}) + "\n## [1.0.0] - 2026-01-01\n\n### Added\n- first\n"
    f = write(tmp_path / "CHANGELOG.md", two)
    p = run([sys.executable, script("validate/changelog.py"), "--root", tmp_path, "--file", f])
    assert p.returncode == 1 and "migration" in p.out
    write(f, sub(two, "### Added\n\n- Median helper.", "### Added\n\n- Median helper. Migration notes: see docs/eos/migration-plan.md."))
    assert run([sys.executable, script("validate/changelog.py"), "--root", tmp_path, "--file", f]).returncode == 0


RN = dict(version="1.1.0", date="2026-02-01", previous_version="1.0.0", highlight="Median helper.", added="median().",
          changed="Docs layout.", fixed="Off-by-one.", migration_notes="None.", flag_name="new-median", flag_owner="alice",
          flag_expires="2026-02-15", flag_removal_task="TASK-9", known_issue="None known.", upgrade_command="pip install app==1.1.0")


def test_release_notes_fill_and_sections():
    text = fill(tpl("release/release-notes-template.md"), RN)
    assert not TOKEN.search(text)
    for h in ("## Highlights", "## Changes", "## Breaking changes and migration notes", "## Feature flags",
              "## Known issues", "## Upgrade and rollback"):
        assert h in text
    assert "docs/eos/ship-report.md" in text  # points at the rollback plan


# ---------------------------------------------------------------- ship report (ship-check.sh)

SR = dict(feature="median", version="1.1.0", commit="abc1234", environment="staging", date="2026-02-01",
          approval_result="PASS", approval_evidence="approvals.jsonl line 1", verdict_result="PASS", verdict_evidence="2 verdicts",
          waiver_result="PASS", waiver_evidence="no waivers", escalation_result="PASS", escalation_evidence="none open",
          bump_result="PASS", bump_evidence="1.1.0 matches feat", flag_result="PASS", flag_evidence="1 flag, expires 2026-02-15",
          gate_result="PASS", gate_evidence="gate-report.json overall passed", rollback_result="PASS",
          flag_name="new-median", flag_owner="alice", flag_expires="2026-02-15", flag_removal_task="TASK-9",
          rollback_command="deploy rollback --to 1.0.0", rollback_trigger="error ratio above 2 percent for 5 minutes",
          rollback_owner="alice", rollback_verified="dry run on staging",
          deploy_command="deploy --env staging --version 1.1.0", signal="http_requests_total 5xx ratio", where="dashboard main",
          alert_and_runbook="HighErrors, docs/eos/runbooks/app.md", incident_status="no incident")


def ship_report(project_dir, text):
    write(project_dir / "docs" / "eos" / "ship-report.md", text)
    return ship(project_dir, "--json")


def test_ship_report_filled_passes_ship_check(project):
    p = ship_report(project, fill(tpl("release/ship-report-template.md"), SR))
    assert p.returncode == 0, p.out
    assert json.loads(p.stdout)["status"] == "passed"


def test_ship_report_unfilled_is_detected_as_unfilled():
    # ship-check only inspects the rollback section's labels, so the unfilled template cannot fail it; the
    # unresolved placeholders are what a reviewer (and this test) must catch.
    raw = tpl("release/ship-report-template.md")
    assert "<rollback_command>" in raw and "<rollback_owner>" in raw and "<rollback_trigger>" in raw


@pytest.mark.parametrize("old,new,frag", [
    ("## Rollback plan", "## Notes", "no Rollback section"),
    ("- Owner: alice\n", "", "lacks: owner"),
    ("- Command: `deploy rollback --to 1.0.0`\n", "", "lacks: command"),
    ("- Trigger: error ratio above 2 percent for 5 minutes\n", "", "lacks: trigger"),
])
def test_ship_report_mutations_fail(project, old, new, frag):
    p = ship_report(project, sub(fill(tpl("release/ship-report-template.md"), SR), old, new))
    assert p.returncode == 1 and frag in p.out + p.stdout, p.out


def test_ship_report_has_flag_table_and_no_post_approval_edits_section_for_evidence():
    raw = tpl("release/ship-report-template.md")
    assert "| Flag | Default | Owner | Expires | Removal task |" in raw
    assert "docs/eos/verification.md" in raw


# ---------------------------------------------------------------- flag register (docs/eos/flags.json)

def test_flag_register_example_from_release_notes_columns(tmp_path):
    flags = [{"name": "new-median", "owner": "alice", "expires": "2026-02-15", "removal_task": "TASK-9",
              "default": "off", "created": "2026-02-01"}]
    write(tmp_path / "docs" / "eos" / "flags.json", json.dumps(flags))
    assert run([script("release/flag-audit.sh"), "--root", tmp_path, "--today", "2026-02-02"]).returncode == 0
    flags[0]["default"] = "on"
    write(tmp_path / "docs" / "eos" / "flags.json", json.dumps(flags))
    assert run([script("release/flag-audit.sh"), "--root", tmp_path, "--today", "2026-02-02"]).returncode == 1


# ---------------------------------------------------------------- migration plan (migrations.py)

MG = dict(title="Add display name", owner="alice", target_date="2026-12-15", contract_by="2027-03-01",
          migrations_dir="migrations", summary="Add users.display_name and retire users.full_name.",
          expand_file="001_add_display_name.sql", migrate_file="002_backfill_display_name.sql",
          contract_file="003_drop_full_name.sql", expand_rollback="drop the new column; nothing reads it yet",
          migrate_rollback="set display_name to NULL", contract_forward_fix="restore the column from backup and backfill",
          table="users", new_column="display_name", column_type="text", verify_query="SELECT count(*) FROM users WHERE display_name IS NULL",
          backfill_expression="full_name", old_column="full_name", verification_plan="count of NULL rows is 0",
          lock_estimate="metadata-only change, under one second", rollback_plan="re-run the previous release")
SQL_BLOCK = re.compile(r"```sql\n(.*?)```", re.S)


def write_migrations(tmp_path, text, values=MG):
    blocks = SQL_BLOCK.findall(text)
    assert len(blocks) == 3
    d = tmp_path / "migrations"
    for name, body in zip((values["expand_file"], values["migrate_file"], values["contract_file"]), blocks):
        write(d / re.sub(r"<[a-z_]+>", "x", name), body)
    return d


def mig_run(tmp_path):
    return run([sys.executable, script("validate/migrations.py"), "--root", tmp_path, "--dir", "migrations", "--today", "2026-12-08"])


def test_migration_plan_filled_passes(tmp_path):
    filled = fill(tpl("migration/migration-plan-template.md"), MG)
    write_migrations(tmp_path, filled)
    p = mig_run(tmp_path)
    assert p.returncode == 0, p.out


def test_migration_plan_unfilled_fails(tmp_path):
    raw = tpl("migration/migration-plan-template.md")
    d = tmp_path / "migrations"
    for i, body in enumerate(SQL_BLOCK.findall(raw)):
        write(d / f"00{i}.sql", body)
    assert mig_run(tmp_path).returncode == 1


@pytest.mark.parametrize("old,new,frag", [
    ("-- verify: SELECT count(*) FROM users WHERE display_name IS NULL\n", "", "MIG-R4"),
    ("-- rollback: drop the new column; nothing reads it yet\n", "", "MIG-R6"),
    ("-- contract-by: 2027-03-01\n", "", "MIG-R6"),
    ("-- phase: contract\n", "", "MIG-R2"),
    ("-- expands: 001_add_display_name.sql\n", "-- expands: nope.sql\n", "MIG-R1"),
])
def test_migration_plan_mutations_fail(tmp_path, old, new, frag):
    filled = sub(fill(tpl("migration/migration-plan-template.md"), MG), old, new)
    d = tmp_path / "migrations"
    blocks = SQL_BLOCK.findall(filled)
    for name, body in zip((MG["expand_file"], MG["migrate_file"], MG["contract_file"]), blocks):
        write(d / name, body)
    p = mig_run(tmp_path)
    assert p.returncode == 1 and frag in p.out, p.out


# ---------------------------------------------------------------- SLO and error budget (nfr_lint.py)

SLO = dict(service="shop", sli_name="Checkout success", sli_outcome="Checkout completes", sli_measurement="load balancer logs",
           good_events="2xx and 3xx checkouts", total_events="all checkouts", sli_target="99.5 %", sli_window="28 days rolling",
           sli_rationale="Guess; no history yet", budget_owner="alice", budget_authors="alice", budget_reviewers="bob",
           budget_approvers="carol", budget_actions="when the budget is spent, freeze feature releases and fix reliability first",
           dependency_policy="logged and excluded after review")
EBP = dict(service="shop", budget_owner="alice", budget_authors="alice", budget_reviewers="bob", budget_approvers="carol",
           healthy_threshold="50 percent", healthy_actions="none", low_threshold="25 percent",
           low_actions="review risky changes before release", spent_actions="freeze feature releases",
           dependency_policy="excluded after review", review_period="quarter")
PRD = REPO / "tests" / "fixtures" / "spec" / "good" / "PRD.md"


def slo_run(tmp_path, text):
    docs = tmp_path / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    shutil.copy(PRD, docs / "PRD.md")
    slo = write(docs / "slo.md", text)
    return run([sys.executable, script("validate/nfr_lint.py"), "--root", tmp_path, "--docs", docs, "--file", docs / "PRD.md", "--slo", slo])


def test_slo_fixture_prd_baseline(tmp_path):
    good = (REPO / "tests" / "fixtures" / "spec" / "good" / "slo.md").read_text()
    assert slo_run(tmp_path, good).returncode == 0


def test_slo_filled_passes(tmp_path):
    p = slo_run(tmp_path, fill(tpl("observability/slo-template.md"), SLO))
    assert p.returncode == 0, p.out


def test_slo_unfilled_fails(tmp_path):
    assert slo_run(tmp_path, tpl("observability/slo-template.md")).returncode == 1


@pytest.mark.parametrize("old,new,frag", [
    ("99.5 %", "100 %", "below 100"),
    ("Approvers: carol", "Approvers:", "Approvers"),
    ("Dependency misses: logged and excluded after review", "", "dependency"),
    ("| Guess; no history yet |", "|  |", "rationale"),
    ("good 2xx and 3xx checkouts / total all checkouts", "2xx checkouts", "good / total"),
])
def test_slo_mutations_fail(tmp_path, old, new, frag):
    p = slo_run(tmp_path, sub(fill(tpl("observability/slo-template.md"), SLO), old, new))
    assert p.returncode == 1 and frag.lower() in p.out.lower(), p.out


def test_error_budget_policy_section_satisfies_nfr_r6(tmp_path):
    slo = fill(tpl("observability/slo-template.md"), SLO)
    ebp = fill(tpl("observability/error-budget-policy-template.md"), EBP)
    section = ebp[ebp.index("## Error budget policy"):]
    combined = slo[:slo.index("## Error budget policy")] + section
    assert slo_run(tmp_path, combined).returncode == 0
    assert slo_run(tmp_path, combined.replace("Reviewers: bob", "Reviewers:")).returncode == 1
    assert not TOKEN.search(ebp)


# ---------------------------------------------------------------- alert rules and runbook (alerts.py, links)

AL = dict(service="shop", alert_name="HighCheckoutErrors", symptom_expression='sum(rate(http_requests_total{code=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) > 0.02',
          alert_summary="Checkout error ratio above 2 percent", runbook_url="docs/eos/runbooks/shop.md",
          ticket_alert_name="SlowCheckout", ticket_expression="histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1",
          ticket_summary="Checkout p95 latency above 1 second")
RB = dict(alert_or_service="HighCheckoutErrors", owner="alice", last_reviewed="2026-02-01", alert_name="HighCheckoutErrors",
          meaning="The checkout error ratio is above 2 percent.", user_impact="Some purchases fail.",
          confirm_step="open the checkout dashboard", recent_changes_step="`git log --since=1.day`",
          rollback_trigger="error ratio above 2 percent for 5 minutes", symptom="5xx spike", cause="bad release",
          check_command="kubectl rollout history deploy/shop", fix="roll back", rollback_command="deploy rollback --to 1.0.0",
          other_mitigations="disable the new-median flag", escalate_when="not mitigated in 30 minutes", contact="oncall-shop",
          postmortem_path="docs/eos/postmortem.md")


def al_run(tmp_path, text):
    f = write(tmp_path / "observability" / "alerts" / "shop.yml", text)
    return run([sys.executable, script("validate/alerts.py"), "--root", tmp_path, "--file", f])


def test_alert_rules_filled_pass_with_runbook(tmp_path):
    write(tmp_path / "docs/eos/runbooks/shop.md", fill(tpl("runbook/runbook-template.md"), RB))
    p = al_run(tmp_path, fill(tpl("observability/alert-rules-template.yaml"), AL))
    assert p.returncode == 0, p.out
    assert "WARN" not in p.out


def test_alert_rules_unfilled_fail(tmp_path):
    assert al_run(tmp_path, tpl("observability/alert-rules-template.yaml")).returncode == 1


@pytest.mark.parametrize("old,new,frag", [
    ('runbook_url: "docs/eos/runbooks/shop.md"', "", "no runbook_url"),
    ('runbook_url: "docs/eos/runbooks/shop.md"', 'runbook_url: "docs/eos/runbooks/missing.md"', "does not exist"),
    ("sum(rate(http_requests_total{code=~\"5..\"}[5m])) / sum(rate(http_requests_total[5m])) > 0.02", "node_cpu_seconds_total > 0.9", "resource metric only"),
])
def test_alert_rules_mutations_fail(tmp_path, old, new, frag):
    write(tmp_path / "docs/eos/runbooks/shop.md", "x")
    p = al_run(tmp_path, sub(fill(tpl("observability/alert-rules-template.yaml"), AL), old, new))
    assert p.returncode == 1 and frag in p.out, p.out


def test_runbook_filled_has_sections_and_links_check_passes(tmp_path):
    text = fill(tpl("runbook/runbook-template.md"), RB)
    assert not TOKEN.search(text)
    for h in ("## What this alert means", "## First five minutes", "## Diagnosis", "## Mitigation", "## Escalation",
              "## After the incident"):
        assert h in text
    write(tmp_path / "docs/eos/runbooks/shop.md", text)
    p = run([sys.executable, script("validate/links.py"), "--root", tmp_path])
    assert p.returncode == 0, p.out


# ---------------------------------------------------------------- retro (dora.py / factory.py inputs)

RT = dict(feature_or_release="1.1.0", period_start="2026-02-01", period_end="2026-02-28", author="alice",
          deployment_frequency="0.5 per week", lead_time="2 days", change_fail_rate="no data", recovery_time="no data",
          rework_rate="no data", loop_cap_hit_rate="0", escalations_by_reason="none", cost_per_shipped_change="no data",
          went_well="Gate caught a seeded bug.", went_wrong="Review round took two passes.", gate="QA gate", defect="off-by-one",
          evidence="gate-report.json", loop_caps="none hit", postmortems="none", proposal="Raise nothing", affected="none", why="n/a")


def test_retro_template_filled_and_names_real_commands():
    raw = tpl("retro/retro-template.md")
    text = fill(raw, RT)
    assert not TOKEN.search(text)
    for h in ("## Numbers", "## What went well", "## Gates that caught real defects", "## Proposals"):
        assert h in text
    assert "scripts/metrics/dora.py" in raw and "scripts/metrics/factory.py" in raw
    for flag in ("--since", "--until", "--root"):
        assert flag in run([sys.executable, script("metrics/dora.py"), "--help"]).out
    assert "--since" in run([sys.executable, script("metrics/factory.py"), "--help"]).out
