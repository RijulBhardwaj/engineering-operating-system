#!/usr/bin/env python3
"""PreToolUse guard for Bash: deny a small set of high-risk commands.

Reads a Claude Code hook payload on stdin. Denies (JSON permissionDecision "deny") when a command:
force-pushes (-f, --force, +refspec; --force-with-lease only toward main/master), skips git hooks
(--no-verify, commit -n), hard-resets while on main/master, or rm -rf's /, ~, $HOME, ., ./, .., *.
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


def check(cmd, cwd, depth=0):
    if depth > 3:
        return None
    for m in SUBST.finditer(cmd):  # command substitution runs too
        r = check(m.group(1) or m.group(2) or "", cwd, depth + 1)
        if r:
            return r
    for seg in segments(cmd):
        toks = strip_prefix([t.lstrip("(").rstrip(")") for t in seg if t.strip("()")])
        if not toks:
            continue
        prog = toks[0].rsplit("/", 1)[-1]
        if prog in SHELLS and "-c" in toks[1:]:
            j = toks.index("-c")
            if j + 1 < len(toks):
                r = check(toks[j + 1], cwd, depth + 1)
                if r:
                    return r
            continue
        if prog == "eval":
            r = check(" ".join(toks[1:]), cwd, depth + 1)
            if r:
                return r
            continue
        r = check_git(toks, cwd) if prog == "git" else check_rm(toks) if prog == "rm" else None
        if r:
            return r
    return None


def raw_fallback(cmd, cwd):
    """Unparseable as a whole (unbalanced quote, heredoc text): check each line on its own."""
    for line in cmd.splitlines():
        try:
            r = check(line, cwd)
        except ValueError:
            r = None
        if r:
            return r
    if re.search(r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*[rR]", cmd) and re.search(r"\s(/|~|\$HOME|\.)(\s|$)", cmd):
        return "rm -rf of a root, home or whole working directory"
    if re.search(r"(^|\s)--no-verify(\s|$)", cmd) and re.search(r"\bgit\b", cmd):
        return "git --no-verify skips the project's git hooks"
    if re.search(r"\bgit\s+push\b.*\s(-f|--force)(\s|$)", cmd):
        return "force push rewrites remote history"
    return None


def decide(payload):
    cmd = (payload.get("tool_input") or {}).get("command") or ""
    cwd = payload.get("cwd")
    try:
        return check(cmd, cwd)
    except ValueError:  # unbalanced quotes: shlex cannot parse
        return raw_fallback(cmd, cwd)


def main():
    try:
        payload = json.load(sys.stdin)
        reason = decide(payload)
    except Exception as e:  # noqa: BLE001 -- fail open by design
        print(f"engineering-os guard: skipped ({type(e).__name__})", file=sys.stderr)
        return 0
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"engineering-os guard: {reason}. If this is really intended, ask the user to run it themselves."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
