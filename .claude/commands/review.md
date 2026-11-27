---
description: Independent review of the current diff against a spec (or a plain review without one)
argument-hint: [SPEC-XXXX] [base branch, default: the repo's default branch]
allowed-tools: Read, Glob, Grep, Bash(git diff:*), Bash(git status:*), Bash(git rev-parse:*), Bash(git symbolic-ref:*), Bash(.claude/bin/task-lock.sh status), Agent, Edit, Write
---

Review the current changes. Arguments: $ARGUMENTS

1. Work out the inputs:
   - Spec ID: from the arguments, otherwise from the active task lock (`.claude/bin/task-lock.sh status`) if
     there is one. Without either, run a plain review.
   - Base: the branch from the arguments, otherwise the repo's default branch
     (`git symbolic-ref refs/remotes/origin/HEAD`), otherwise ask.
2. Delegate to the project's reviewer subagent; if it has none, use a fresh general-purpose agent and tell it
   to review the diff against the spec's acceptance criteria and the project's conventions, and to end with
   PASS or FAIL and a list of items marked BLOCKING or SHOULD-FIX. Brief it with the spec ID (if any), the
   base commit or branch, and nothing else. Do not summarize your own work or argue for it in the brief.
3. Relay its report unchanged.
4. On FAIL, use the project's code-review-handling skill if it has one. Either way: verify each blocking item
   before fixing it, push back with evidence where it is wrong, fix the rest within the task scope. Fix only
   BLOCKING items here.
5. Then run the reviewer once more in re-check mode: brief it with "re-check", the earlier report's blocking
   items and the commit or diff they were fixed in. That is the last review round. If it still fails, hand the
   remaining items to the owner and stop.
6. SHOULD-FIX items never start another round. List them for the owner as follow-ups, numbered. Fix one now only
   when the owner picks it, then run the checks for the touched packages or modules, not the reviewer.

Budget: one full review plus at most one re-check per task. On PASS (with or without should-fix items), suggest
`/done`.
