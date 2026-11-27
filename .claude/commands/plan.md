---
description: Write the implementation plan for an approved spec, including the scope that /implement locks
argument-hint: SPEC-XXXX
allowed-tools: Read, Edit, Glob, Grep, Agent
---

Produce the implementation plan for $ARGUMENTS and write it into the spec's `## Implementation plan` section
(create the section if it is missing).

1. Find and read the spec. If $ARGUMENTS matches no spec or more than one, stop and ask.
   If the spec's status is not `Approved`, stop and say so.
2. Read the project's conventions first (CLAUDE.md, CONTRIBUTING, ADRs, existing plans) and follow them.
   Explore the code the change touches. Use any project skills that apply to the areas involved.
3. Write the plan. Include only the sections that apply to this change; write "None" rather than dropping a
   section the reader would expect:
   - **Scope**: a fenced `scope` block that `/implement` turns into the edit lock. One glob per line,
     repo-relative, including test paths. Keep it as narrow as possible; `*` crosses directories.
     ````
     ```scope
     src/<module>/*
     test/<module>*
     ```
     ````
   - **Contracts**: public interfaces, schemas, types or events added or changed; error codes; whether the change
     is breaking; who consumes them.
   - **Persistence**: data model changes (tables, fields, constraints, indexes), the migration, and what a rollback
     loses.
   - **Interfaces**: endpoints, commands, jobs or other entry points: shape, responses/status codes, authorization,
     and the ACs each covers.
   - **UI**: routes/screens, components, states (loading, empty, error), copy and i18n keys.
   - **Tests**: for every in-scope AC, the test file and test name, so an unmapped AC is visible now.
     - Deferred checks: ACs that can only be verified once another spec is implemented. List each with the spec
       that will verify it. When this plan verifies ACs deferred from an earlier spec, list them in the test table
       and include that spec's file in the scope block.
   - **Sequence**: commit-sized steps, outside in: contracts → data/migration → failing tests → implementation →
     UI. Adjust the order to the project's layers.
   - **Risks**: what could invalidate the plan, and the cheapest way to find out early.
   - **New dependencies**: each justified. None by default.
4. Set the plan status to `Draft`, or leave it at `Draft` if it already is.

Do not write code. Stop and suggest `/spec-review $ARGUMENTS plan`, then wait for the owner's approval.
