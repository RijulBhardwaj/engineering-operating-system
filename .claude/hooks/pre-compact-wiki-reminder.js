// PreCompact hook: the mechanical half of knowledge-wiki-ops.md.
// Claude Code reads a PreCompact hook's plain stdout as instructions for the compaction
// summary; hookSpecificOutput.additionalContext is ignored for this event, so the earlier
// JSON form never reached the model. No model turn runs before the summary, so the hook
// cannot ask for filing "before compaction"; instead it makes the summary carry the
// unfiled work forward, and the next turn files it.
const HARNESS_WIKI = "knowledge/wiki/ in the engineering-operating-system harness";

process.stdout.write(
  "In the summary, add a section 'Not yet filed in the knowledge vault' listing every " +
  "substantial decision, fix, finished feature or new tool from this session that has not " +
  "already been filed into " + HARNESS_WIKI + " (project home note plus a knowledge/log.md " +
  "ingest entry). Write 'none' if everything is filed. The first turn after compaction files " +
  "the listed items, per .claude/rules/knowledge-wiki-ops.md.\n"
);
