# AI Code Tagging Policy

Work produced by an AI agent is labelled as such, so review attention goes where AI output is weakest.

## Rules

1. Every commit made by an agent ends with the attribution trailer the session provides (for example `Co-Authored-By:`).
2. Every pull request description made by an agent says it is AI-generated and carries the provided attribution line.
3. Never claim human authorship of AI-written code, text or commits, and never remove an attribution line.
4. Mixed work is labelled as mixed; do not label by guesswork.
5. Reviewers of AI-tagged changes focus on:
   - security: input validation, authz, secrets, injection;
   - error handling and failure paths;
   - integration with existing modules;
   - duplication of logic that already exists elsewhere in the repo;
   - invented APIs, packages or options (check they exist);
   - tests that assert too little.
   Style is left to the linter.
   Why: AI code is usually well formatted but misses repo context and edge cases.
6. The tag does not lower the bar: AI code passes the same gate as human code.
7. The agent that wrote a change does not approve it (see `agent-orchestration.md`).

## Checked by

- Commit trailers and PR text: manual review; `commit-policy.md` describes the format.
- No-self-approval: stage 8 review council with a fresh reviewer.
