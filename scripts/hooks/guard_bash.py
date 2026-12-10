#!/usr/bin/env python3
"""PreToolUse guard for Bash: deny a small set of high-risk commands, ask before shared-state ones.

Reads a Claude Code hook payload on stdin. Denies (JSON permissionDecision "deny") when a command:
force-pushes (-f, --force, +refspec; --force-with-lease only toward main/master), skips git hooks
(--no-verify, commit -n), hard-resets while on main/master, or rm -rf's /, ~, $HOME, ., ./, .., *.
Asks (permissionDecision "ask") before merges, pushes to main/master, deploys and publishes
(kubectl apply, terraform apply, helm upgrade, npm publish, docker push, vercel --prod, gh pr merge, ...);
`--dry-run` never asks. Deny wins over ask.
Segments split on && || ; | and newlines; `bash|sh|zsh -c "..."` and `eval "..."` are re-parsed.
A seatbelt, not a sandbox: variable indirection ($CMD) is not resolved. Any error -> allow (fail open).
Test without a session: `echo '{"tool_input":{"command":"git push -f"}}' | python3 guard_bash.py`.
"""
import json
import re
import shlex
import subprocess
import sys

PROTECTED = {"main", "master"}
SHELLS = {"bash", "sh", "zsh", "dash"}
RM_DANGER = {"/", "/*", "~", "~/", "$HOME", "${HOME}", "$HOME/", ".", "./", "..", "../", "*", "./*",
             ".git", "./.git", "$PWD", "${PWD}", "$PWD/", "${PWD}/"}
GIT_OPTS_WITH_ARG = {"-c", "-C", "--git-dir", "--work-tree", "--namespace"}


def current_branch(cwd):
    try:
        return subprocess.run(["git", "branch", "--show-current"], cwd=cwd or None, capture_output=True,
                              text=True, timeout=3, check=False).stdout.strip()
    except Exception:  # noqa: BLE001 -- no git or timeout: treat branch as unknown
        return ""


def segments(cmd):
    """Split a command line into token lists on shell control operators (quote-aware)."""
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lex.whitespace_split = True
    out, cur = [], []
    for tok in lex:
        if tok and set(tok) <= set(";&|"):
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        out.append(cur)
    return out


def strip_prefix(toks):
    """Drop env assignments and wrappers like sudo/env/time/nohup/command."""
    i = 0
    while i < len(toks) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]) or toks[i] in {"sudo", "env", "time", "nohup", "command", "exec"}):
        i += 1
    return toks[i:]


def check_git(toks, cwd):
    i = 1
    while i < len(toks) and toks[i].startswith("-"):
        i += 2 if toks[i] in GIT_OPTS_WITH_ARG else 1
    if i >= len(toks):
        return None
    sub, args = toks[i], toks[i + 1:]
    if "--no-verify" in args and sub in {"commit", "push", "merge", "am", "rebase", "cherry-pick"}:
        return f"git {sub} --no-verify skips the project's git hooks"
    if sub == "commit" and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a) and not a.startswith("--") for a in args):
        return "git commit -n skips the project's git hooks"
    if sub == "push":
        if any(a in {"-f", "--force"} or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) for a in args):
            return "force push rewrites remote history"
        if any(a.startswith("+") for a in args if not a.startswith("-")):
            return "force push via +refspec rewrites remote history"
        refs = [a for a in args if not a.startswith("-")][1:]
        if any(r.startswith(":") and r[1:].replace("refs/heads/", "") in PROTECTED for r in refs):
            return "push :main deletes the protected remote branch"
        if ("--delete" in args or "-d" in args) and {r.replace("refs/heads/", "") for r in refs} & PROTECTED:
            return "push --delete would delete the protected remote branch"
        if any(a.startswith(("--force-with-lease", "--force-if-includes")) for a in args):
            refs = [a for a in args if not a.startswith("-")][1:]
            targets = {r.split(":")[-1].replace("refs/heads/", "") for r in refs} or {current_branch(cwd)}
            if targets & PROTECTED:
                return "force push (even with lease) to main/master"
    if sub == "reset" and "--hard" in args and current_branch(cwd) in PROTECTED:
        return "git reset --hard on main/master discards work"
    return None


def check_rm(toks):
    flags = "".join(t[1:] for t in toks[1:] if t.startswith("-") and not t.startswith("--"))
    long = {t for t in toks[1:] if t.startswith("--")}
    recursive = "r" in flags or "R" in flags or "--recursive" in long
    force = "f" in flags or "--force" in long
    if recursive and force:
        for t in toks[1:]:
            if not t.startswith("-") and (t in RM_DANGER or t.rstrip("/") in {"", "~", "$HOME", "${HOME}"}):
                return f"rm -rf {t} would delete a root, home or whole working directory"
    return None


SUBST = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")


def walk(cmd, cwd, seg_fn, depth=0):
    """Apply seg_fn(tokens, cwd) to every simple command in cmd, including nested shells."""
    if depth > 3:
        return None
    for m in SUBST.finditer(cmd):  # command substitution runs too
        r = walk(m.group(1) or m.group(2) or "", cwd, seg_fn, depth + 1)
        if r:
            return r
    for seg in segments(cmd):
        toks = strip_prefix([t.lstrip("(").rstrip(")") for t in seg if t.strip("()")])
        if not toks:
            continue
        prog = toks[0].rsplit("/", 1)[-1]
        if prog in SHELLS and "-c" in toks[1:]:
            j = toks.index("-c")
            r = walk(toks[j + 1], cwd, seg_fn, depth + 1) if j + 1 < len(toks) else None
            if r:
                return r
            continue
        if prog == "eval":
            r = walk(" ".join(toks[1:]), cwd, seg_fn, depth + 1)
            if r:
                return r
            continue
        r = seg_fn(toks, cwd)
        if r:
            return r
    return None


def deny_seg(toks, cwd):
    prog = toks[0].rsplit("/", 1)[-1]
    return check_git(toks, cwd) if prog == "git" else check_rm(toks) if prog == "rm" else None


def git_sub(toks):
    i = 1
    while i < len(toks) and toks[i].startswith("-"):
        i += 2 if toks[i] in GIT_OPTS_WITH_ARG else 1
    return (toks[i], toks[i + 1:]) if i < len(toks) else (None, [])


DEPLOY = {  # program -> subcommands that change shared state (None = any use)
    "kubectl": {"apply", "delete", "create", "replace", "patch", "scale", "set", "drain", "cordon"},
    "terraform": {"apply", "destroy", "import"}, "tofu": {"apply", "destroy", "import"},
    "helm": {"install", "upgrade", "uninstall", "rollback", "delete"},
    "docker": {"push"}, "podman": {"push"},
    "npm": {"publish", "unpublish", "deprecate"}, "pnpm": {"publish"}, "yarn": {"publish"},
    "cargo": {"publish"}, "twine": {"upload"}, "gem": {"push"},
    "fly": {"deploy"}, "flyctl": {"deploy"}, "firebase": {"deploy"}, "netlify": {"deploy"},
    "serverless": {"deploy"}, "sls": {"deploy"}, "cdk": {"deploy", "destroy"},
    "pulumi": {"up", "destroy"}, "heroku": {"releases:rollback"}, "eb": {"deploy"},
    "poetry": {"publish"}, "uv": {"publish"}, "hatch": {"publish"}, "flit": {"publish"}, "bun": {"publish"},
    "wrangler": {"deploy", "publish"}, "railway": {"up"}, "render": {"deploy"}, "ansible-playbook": None,
    "gcloud": {"deploy"}, "aws": {"deploy", "update-stack", "create-stack", "delete-stack"}, "az": {"deploy"},
    "supabase": {"push", "deploy"}, "skaffold": {"run", "deploy"}, "argocd": {"sync"},
}
WRAPPERS = {"npx", "pnpx", "bunx", "pipx", "dotenv"}
SCRIPT_RUNNERS = {"npm", "pnpm", "yarn", "bun", "make", "just", "task"}
SCRIPT_WORDS = re.compile(r"(?i)deploy|release|publish|promote|rollout")


def ask_seg(toks, cwd):
    """Actions with shared or external effect: ask the human (human-approval-points policy)."""
    prog = toks[0].rsplit("/", 1)[-1]
    args = toks[1:]
    while prog in WRAPPERS and args:  # npx vercel --prod -> vercel --prod
        prog, args = args[0].rsplit("/", 1)[-1], args[1:]
    if re.fullmatch(r"python[0-9.]*|py", prog) and args[:1] == ["-m"] and len(args) > 1:
        prog, args = args[1], args[2:]  # python -m twine upload -> twine upload
    if prog == "git":
        sub, rest = git_sub(toks)
        if sub == "merge" and "--abort" not in rest and current_branch(cwd) in PROTECTED:
            return "merge into main/master"
        if sub == "push":
            refs = [a for a in rest if not a.startswith("-")]
            targets = {r.split(":")[-1].replace("refs/heads/", "") for r in refs[1:]}
            if not refs[1:]:
                targets = {current_branch(cwd)}
            if "HEAD" in targets:
                targets = (targets - {"HEAD"}) | {current_branch(cwd)}
            if targets & PROTECTED:
                return "push to main/master"
        return None
    if prog == "gh":
        if args[:2] == ["pr", "merge"] or args[:2] == ["release", "create"]:
            return f"gh {args[0]} {args[1]}"
        if args[:2] == ["workflow", "run"]:
            return "gh workflow run can trigger a deploy"
        if args[:1] == ["api"] and re.search(r"/pulls/\d+/merge\b|/merges\b", " ".join(args)):
            return "merge through the GitHub API"
        return None
    if prog == "vercel" and "--prod" in args:
        return "production deploy"
    if prog in SCRIPT_RUNNERS:  # npm run deploy, make release, ...
        words = [a for a in args if not a.startswith("-")]
        if prog in {"npm", "pnpm", "yarn", "bun"}:
            target = words[1] if words[:1] in (["run"], ["run-script"]) and len(words) > 1 else None
        else:
            target = words[0] if words else None
        if target and SCRIPT_WORDS.search(target) and "--dry-run" not in args:
            return f"{prog} {target} looks like a deploy or release script"
    if prog in DEPLOY and DEPLOY[prog] is None:
        return f"{prog} changes shared or external state"
    if prog == "kubectl" and any(a == "rollout" for a in args):
        words = [a for a in args if not a.startswith("-")]
        if words[words.index("rollout") + 1:words.index("rollout") + 2] in (["restart"], ["undo"], ["pause"], ["resume"]):
            return "kubectl rollout changes a live deployment"
    subs = DEPLOY.get(prog)
    if subs and args:
        if any(a in {"--dry-run", "--dryrun"} or a.startswith("--dry-run=") for a in args):
            return None
        # first few positional words, so option values like `-n prod` do not hide the subcommand
        words = [a for a in args if not a.startswith("-")][:4]
        hit = next((w for w in words if w in subs), None)
        if hit:
            return f"{prog} {hit} changes shared or external state"
    return None


def check(cmd, cwd):
    return walk(cmd, cwd, deny_seg)


def raw_fallback(cmd, cwd, seg_fn=deny_seg):
    """Unparseable as a whole (unbalanced quote, heredoc text): check each line on its own."""
    for line in cmd.splitlines():
        try:
            r = walk(line, cwd, seg_fn)
        except ValueError:
            r = None
        if r:
            return r
    if seg_fn is not deny_seg:
        return None
    if re.search(r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*[rR]", cmd) and re.search(r"\s(/|~|\$HOME|\.)(\s|$)", cmd):
        return "rm -rf of a root, home or whole working directory"
    if re.search(r"(^|\s)--no-verify(\s|$)", cmd) and re.search(r"\bgit\b", cmd):
        return "git --no-verify skips the project's git hooks"
    if re.search(r"\bgit\s+push\b.*\s(-f|--force)(\s|$)", cmd):
        return "force push rewrites remote history"
    return None


def decide(payload):
    """Return ("deny"|"ask", reason) or None. Deny always wins over ask."""
    cmd = (payload.get("tool_input") or {}).get("command") or ""
    cwd = payload.get("cwd")
    try:
        r = check(cmd, cwd)
        if r:
            return "deny", r
        r = walk(cmd, cwd, ask_seg)
    except ValueError:  # unbalanced quotes: shlex cannot parse
        r = raw_fallback(cmd, cwd)
        if r:
            return "deny", r
        r = raw_fallback(cmd, cwd, ask_seg)
    return ("ask", r) if r else None


def main():
    try:
        payload = json.load(sys.stdin)
        result = decide(payload)
    except Exception as e:  # noqa: BLE001 -- fail open by design
        print(f"engineering-os guard: skipped ({type(e).__name__})", file=sys.stderr)
        return 0
    if result:
        kind, reason = result
        tail = ("If this is really intended, ask the user to run it themselves; in an unattended run, "
                "report the blocked command in your final message instead." if kind == "deny"
                else "Needs explicit human approval (policies/human-approval-points.md).")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": kind,
            "permissionDecisionReason": f"engineering-os guard: {reason}. {tail}"}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
