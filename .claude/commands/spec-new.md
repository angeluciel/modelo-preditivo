---
description: Draft a new spec from the documentation (*.md, RFC) and existing specs
argument-hint: <short description of the capability, or a ticket id>
allowed-tools: Read, Write, Edit, Glob, Grep # mcp for jira/linear
---

Draft a new specification for: $ARGUMENTS

Load the `spec-workflow` skill first and follow it.

1. If a Linear/Jira ticket is given, read it. A ticket's acceptance criteria are input, not approval.
2. Read `docs/specs/SPEC-TEMPLATE.md`, the existing specs in `docs/specs/`.
3. Identify the RF/RN IDs this capability satisfies, quoting their documentation. If it satisfies none,
   stop and say so: that needs an owner decision before it needs a spec.
4. Take the next free `SPEC-XXXX` number and write `docs/specs/SPEC-XXXX-<slug>.md` from the template,
   `status: Draft`, `plan_status: Draft`, version `0.1`. Leave the Implementation plan empty.
5. Put every gap or contradiction in the spec's Open questions section with a proposed answer.
   Never fill a gap by inventing a requirement.

Do not write production code or tests.

Report in under 15 lines: path, AC range, requirements covered, assumptions, blocking open questions.
Then suggest `/spec-review SPEC-XXXX`.
