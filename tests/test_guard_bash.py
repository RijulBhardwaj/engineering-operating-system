"""REQ-1: guard_bash.py denies high-risk commands and allows ordinary ones."""
import json
import subprocess

import pytest
from conftest import PY, run, script

DENY = [
    "git push -f",
    "git push --force origin feat",
    "git push origin +main",
    "git push -uf origin feat",
    "git -c core.x=y push --force",
    "git -C /tmp/x push -f origin feat",
    'bash -c "git push --force origin x"',
    "sh -c 'cd x && git push -f'",
    'eval "git push -f"',
    "make && git commit --no-verify -m wip",
    "git commit -n -m wip",
    "git commit -anm wip",
    "git push --no-verify",
    "git push --force-with-lease origin main",
    "git push --force-with-lease origin feat:main",
    "rm -rf /",
    "rm -rf ~",
    "rm -fr $HOME",
    "rm -rf .",
    "rm -rf ./",
    "rm -rf *",
    "rm -r -f ..",
    "sudo rm -rf /",
    "FOO=1 git push -f",
    "ls; git push -f",
    "echo x | git commit --no-verify -F -",
    # review findings F3, F5, F6
    "git push origin :main",
    "git push --delete origin main",
    "echo $(git push -f)",
    "echo `git push -f`",
    "(git push -f)",
    "rm -rf .git",
    "rm -rf $PWD",
]
ALLOW = [
    "git push origin feat",
    "git push -u origin claude/x",
    "git push --force-with-lease origin feat",
    'git commit -m "explain why --no-verify is banned"',
    "git commit -m 'never use git push -f'",
    "git commit --amend -m x",
    "git commit -am x",
    "rm -rf build",
    "rm -rf ./node_modules",
    "rm -f /tmp/x.log",
    "rm -r docs/old",
    "echo git push -f",
    "git log --oneline -n 5",
    "git reset --hard HEAD~1",  # tmp dir is not on main/master
    "grep -rn -- --force src",
    "pytest -q",
    "git push -d origin feat",
    "git status && (cd x && make)",
]


def guard(cmd, cwd):
    p = run([PY, script("hooks/guard_bash.py")], input=json.dumps({"tool_input": {"command": cmd}, "cwd": str(cwd)}))
    assert p.returncode == 0, p.out
    return json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else None


@pytest.mark.parametrize("cmd", DENY)
def test_denies(cmd, tmp_path):
    out = guard(cmd, tmp_path)
    assert out and out["permissionDecision"] == "deny", cmd
    assert out["hookEventName"] == "PreToolUse" and out["permissionDecisionReason"]


@pytest.mark.parametrize("cmd", ALLOW)
def test_allows(cmd, tmp_path):
    assert guard(cmd, tmp_path) is None, cmd


def test_reset_hard_denied_on_main(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    out = guard("git reset --hard HEAD~1", tmp_path)
    assert out and out["permissionDecision"] == "deny"


def test_unbalanced_quotes_fall_back_to_raw_check(tmp_path):
    assert guard("git push -f 'oops", tmp_path)
    assert guard("echo 'oops", tmp_path) is None


@pytest.mark.parametrize("payload", ["not json", "{}", '{"tool_input": null}'])
def test_bad_payload_fails_open(payload):
    p = run([PY, script("hooks/guard_bash.py")], input=payload)
    assert p.returncode == 0 and "deny" not in p.stdout


def test_runner_fails_open_without_python(tmp_path):
    p = run(["/bin/bash", script("hooks/run-py.sh"), script("hooks/guard_bash.py")],
            env={"PATH": str(tmp_path), "EOS_PYTHON": ""}, input='{"tool_input":{"command":"git push -f"}}')
    assert p.returncode == 0 and "no Python found" in p.stderr


def test_runner_fails_open_on_crash(tmp_path):
    bad = tmp_path / "boom.py"
    bad.write_text("raise SystemExit(7)\n")
    p = run(["bash", script("hooks/run-py.sh"), bad], input="")
    assert p.returncode == 0 and "fail-open" in p.stderr


def test_runner_passes_deliberate_block(tmp_path):
    blk = tmp_path / "blk.py"
    blk.write_text("raise SystemExit(2)\n")
    assert run(["bash", script("hooks/run-py.sh"), blk], input="").returncode == 2


def test_heredoc_with_apostrophe_still_checks_other_lines(tmp_path):
    """Review finding F4: an unparseable heredoc must not switch off the other checks."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    out = guard("git commit -F - <<EOF\ndon't\nEOF\ngit reset --hard", tmp_path)
    assert out and out["permissionDecision"] == "deny"


ASK = [
    "git push origin main",
    "git push origin HEAD:main",
    "git push origin feat:master",
    "git -C x push origin main",
    "git push -u origin refs/heads/main",
    "make && gh pr merge 3 --squash",
    'sh -c "terraform apply -auto-approve"',
    "gh api -X PUT repos/o/r/pulls/1/merge",
    "kubectl apply -f deploy.yaml",
    "kubectl -n prod delete pod x",
    "helm upgrade app ./chart",
    "npm publish",
    "docker push registry/app:1",
    "vercel --prod",
    "twine upload dist/*",
    "gh release create v1.0.0",
    # review findings F2, F3 (wrappers and more deploy/publish tools)
    "npx vercel --prod",
    "vercel deploy --prod",
    "poetry publish",
    "uv publish",
    "python -m twine upload dist/*",
    "gcloud run deploy svc --image x",
    "aws cloudformation deploy --template-file t.yaml",
    "wrangler deploy",
    "supabase db push",
    "ansible-playbook site.yml",
    "npm run deploy",
    "make release",
    "gh workflow run deploy.yml",
    "kubectl rollout restart deploy/x",
]
NO_ASK = [
    "git push origin feat",
    "git push -u origin claude/x",
    "terraform plan",
    "kubectl get pods",
    "npm publish --dry-run",
    "helm template ./chart",
    "gh pr view 3",
    "gh pr create --draft",
    "docker build -t app .",
    "git fetch origin main",
    "git log origin/main",
    "kubectl rollout status deploy/x",
    "npm run build",
    "make test",
    "gcloud config list",
    "aws s3 ls",
    "python -m pytest -q",
    "npx eslint .",
    "git merge feature",  # tmp dir is not on main
]


@pytest.mark.parametrize("cmd", ASK)
def test_asks(cmd, tmp_path):
    out = guard(cmd, tmp_path)
    assert out and out["permissionDecision"] == "ask", cmd
    assert "human-approval-points" in out["permissionDecisionReason"]


@pytest.mark.parametrize("cmd", NO_ASK)
def test_no_ask(cmd, tmp_path):
    assert guard(cmd, tmp_path) is None, cmd


def test_plain_push_on_main_asks(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    assert guard("git push", tmp_path)["permissionDecision"] == "ask"


def test_deny_wins_over_ask(tmp_path):
    assert guard("git push -f origin main", tmp_path)["permissionDecision"] == "deny"


def test_merge_on_main_asks(tmp_path):
    """Review finding F1."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    assert guard("git merge feature", tmp_path)["permissionDecision"] == "ask"
    assert guard("git merge --abort", tmp_path) is None
