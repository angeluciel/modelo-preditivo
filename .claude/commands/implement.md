---
description: Implement an approved spec and plan, locked to the plan's scope
argument-hint: SPEC-XXXX [AC-XXXX-NN ...]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent
---

Implement $ARGUMENTS.

1. Run `.claude/bin/task-lock.sh start $ARGUMENTS`. It refuses unless the spec and plan are Approved,
   dependencies are Implemented and the plan has a scope block. If it refuses, or the script is missing,
   report the reason and stop. Do not edit the spec to make it pass.
2. Read the project's conventions (CLAUDE.md, CONTRIBUTING, ADRs) and follow the plan's sequence.
   Use any project skills that apply to the areas involved.
3. Before production code, write failing tests for the in-scope ACs, using the project's test-writing
   subagent if it has one. Confirm they fail because the behavior is missing, not because of setup errors.
4. Implement until those tests pass. Then run the project's lint, typecheck and test commands for every
   touched package or module and for its consumers. When a shared contract changes, check every side that
   uses it.
5. If a needed edit is blocked by the scope lock, or the spec turns out wrong or incomplete: stop that part,
   describe the change you need and why, and wait for the owner. Never change acceptance criteria to fit the code.
   Unaffected work can continue.
6. Note follow-ups you noticed but did not do. Do not do them.

When done, run `/review $1`. Do not commit.
