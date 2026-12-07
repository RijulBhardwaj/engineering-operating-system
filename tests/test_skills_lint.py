from conftest import run, script, write

L = script("validate/skills_lint.py")
GOOD = "---\nname: {n}\ndescription: {d}\n{extra}---\n# T\n{body}\n"
DESC = "Does a useful thing. Use when the user asks for the useful thing."


def skill(root, name="demo", d=DESC, extra="", body="", fname=None):
    write(root / "skills" / name / "SKILL.md",
          GOOD.format(n=fname or name, d=__import__("json").dumps(d), extra=extra, body=body))


def test_real_repo_skills_pass():
    p = run([L])
    assert p.returncode == 0, p.out


def test_valid_skill_passes(root):
    assert run([L, "--root", root]).returncode == 0


def test_name_must_match_folder(root):
    skill(root, "demo", fname="other")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "!= folder" in p.out


def test_description_too_short(root):
    skill(root, d="Use when x")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "too short" in p.out


def test_description_needs_trigger_phrase(root):
    skill(root, d="A long enough description that never says anything about when it applies.")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "trigger phrase" in p.out


def test_quoted_phrase_counts_as_trigger(root):
    skill(root, d='A long enough description for the router: "what stage am I in" and friends.')
    assert run([L, "--root", root]).returncode == 0


def test_500_line_limit(root):
    skill(root, body="\n".join(["line"] * 500))
    p = run([L, "--root", root])
    assert p.returncode == 1 and "limit < 500" in p.out


def test_missing_frontmatter(root):
    write(root / "skills/demo/SKILL.md", "# no frontmatter\n")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "frontmatter" in p.out


def test_missing_referenced_file_fails_and_present_passes(root):
    skill(root, body="Run `${CLAUDE_SKILL_DIR}/scripts/x.sh` now.")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "referenced file missing" in p.out
    write(root / "skills/demo/scripts/x.sh", "#!/bin/sh\n")
    assert run([L, "--root", root]).returncode == 0


def test_plugin_root_reference_checked(root):
    skill(root, body="Run `${CLAUDE_PLUGIN_ROOT}/scripts/nope.sh`.")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "scripts/nope.sh" in p.out


def test_allowed_tools_valid_and_invalid(root):
    skill(root, extra="allowed-tools: Read Bash(git status:*) mcp__x__y\n")
    assert run([L, "--root", root]).returncode == 0
    skill(root, extra="allowed-tools: read, ???\n")
    p = run([L, "--root", root])
    assert p.returncode == 1 and "invalid allowed-tools" in p.out


def test_missing_skills_dir_fails(tmp_path):
    p = run([L, "--root", tmp_path])
    assert p.returncode == 1 and "directory missing" in p.out
