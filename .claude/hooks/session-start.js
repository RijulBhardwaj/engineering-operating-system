// SessionStart hook: force the harness's CLAUDE.md into every session's context
// automatically, regardless of which project directory the session starts in.
// Instructions and memory can be forgotten or skipped under compaction; a hook can't be.
const fs = require("fs");
const path = require("path");

// Harness location: $EOS_HARNESS_DIR if set, else two levels up from this file
// (<harness>/.claude/hooks/session-start.js), so the hook works on any machine.
const HARNESS_DIR = process.env.EOS_HARNESS_DIR || path.resolve(__dirname, "..", "..");
const HARNESS_CLAUDE_MD = path.join(HARNESS_DIR, "CLAUDE.md");

// Inside the harness repo Claude Code already loads this CLAUDE.md; injecting it again
// would send the same text twice on every request of the session.
const norm = (p) => path.resolve(p).replace(/\\/g, "/").toLowerCase();
const projectDir = process.env.CLAUDE_PROJECT_DIR || process.cwd();
if (norm(path.join(projectDir, "CLAUDE.md")) === norm(HARNESS_CLAUDE_MD)) {
  process.exit(0);
}

let body;
try {
  body = fs.readFileSync(HARNESS_CLAUDE_MD, "utf8");
} catch (e) {
  body = "HARNESS CLAUDE.md NOT FOUND at " + HARNESS_CLAUDE_MD + " (set EOS_HARNESS_DIR) -- " + e.message;
}

const additionalContext =
  "[engineering-operating-system harness -- force-loaded by a SessionStart hook, not optional reading]\n\n" +
  body +
  "\n\nIf the current project is registered in projects/project-registry.yaml above, check that " +
  "entry and the project's own state file (docs/SESSION_STATE.md, or docs/eos/progress.md in an " +
  "EOS project) before starting real work.";

process.stdout.write(JSON.stringify({
  hookSpecificOutput: { hookEventName: "SessionStart", additionalContext },
}));
