# {{PROJECT_NAME}} — agent guide

<!-- One line on what the product is, then the repo layout. -->

{{ONE_LINE_PRODUCT_DESCRIPTION}}. {{REPO_LAYOUT, e.g. "Turborepo + pnpm monorepo"}}.
{{LANGUAGE_RULE, e.g. "Product docs are in Portuguese; code, commits and agent files are in English."}}

This is the shared project contract for coding agents. Claude Code reads `CLAUDE.md`, which states the same
rules in short form; keep the two consistent. Procedures live in commands and skills; this guide holds policy
and the project facts they rely on. Do not restate a command's steps here.

## Sources of truth

- **Scope and behavior:** explicit owner-approved decisions and approved feature specs. Until a capability has
  a spec, use its owner-approved acceptance criteria in {{TRACKER, e.g. Linear}} and the relevant requirement
  sections to draft one. A ticket's existence is not approval of a spec.
- **Evidence:** stakeholder statements and operational examples inform requirements. Cite their source.
  Evidence contradicting an approved requirement triggers a proposed correction, not a unilateral scope change.
- **Architecture:** accepted ADRs, shared contracts and the documented architecture. Code shows what exists,
  not necessarily what is intended.
- **Skills and reference docs:** procedures and navigation, never a replacement for authoritative sources.

An explicitly approved revision supersedes the older decision it names. Otherwise, if a ticket, spec,
requirement, design, schema or implementation disagrees, name the conflict and ask the owner. Do not silently
choose, invent requirements, or treat an unapproved proposal as a decision. Continue work unaffected by it.

## Project facts

<!-- The generic commands and agents read these. Fill every line or delete it if it does not apply. -->

| Fact                             | Value                                                                    |
| -------------------------------- | ------------------------------------------------------------------------ |
| Requirements docs                | {{e.g. `docs/RFC-segmented/**`, `docs/schema.dbml`}}                     |
| Specs and template               | {{e.g. `docs/specs/SPEC-XXXX-<slug>.md`, `docs/specs/SPEC-TEMPLATE.md`}} |
| API and error conventions        | {{e.g. `docs/architecture/api-convention.md`}}                           |
| Shared contracts (single source) | {{e.g. `packages/schemas`}}                                              |
| Supported locales                | {{e.g. `pt-BR`, `en`}}                                                   |
| Design tokens                    | {{e.g. `apps/web/src/styles/tokens/**`}}                                 |
| Base branch for reviews          | {{e.g. `dev`}}                                                           |
| Work tracker                     | {{e.g. Linear}}                                                          |

## Map (who owns what)

| Path                                           | Domain                         | Owner                                                                    | Skill / reference                                       |
| ---------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------ | ------------------------------------------------------- |
| {{requirements paths}}, {{tracker}}            | Requirements (read)            | main session                                                             | {{spec skill}}                                          |
| {{specs path}}                                 | Specs and implementation plans | main session (`/spec-new`, `/plan`); `spec-reviewer` reviews (read-only) | {{spec skill}}, {{spec template}}                       |
| {{path}}                                       | {{domain}}                     | {{agent}}                                                                | {{skill or doc}}                                        |
| tests for a spec's ACs, before production code | Failing tests                  | {{test-writing agent, e.g. `test-author`}}                               | {{TDD skill}}                                           |
| {{CI / platform paths}}                        | Platform / CI                  | main session                                                             | —                                                       |
| any diff                                       | Review                         | `reviewer` (read-only, via `/review`)                                    | {{review-handling skill, e.g. `receiving-code-review`}} |

When a command or agent refers to "the project's" reviewer, test-writing subagent, review-handling skill or
domain skills, it means the entry in this table. Agents are defined in `.claude/agents/*.md` and skills in
`.claude/skills/`. The most specific path owns the file. Reading requirements or the tracker does not grant
write access to them; changes there require an explicit assignment.

## Context and ownership rules

1. **Skill before sources.** Read the domain's skill and reference doc before exploring it.
2. **Stay within the assigned domain.** When you need something from another domain or the owner, stop that
   part and report: who owns it, the missing fact or artifact, and the blocked acceptance criterion.
   The main session routes it.
3. **One writer per path.** Only the assigned owner edits a path. Serialize changes to shared documents and
   contracts. Reviewers return findings; writers apply fixes.
4. **Small-task exception.** For a small single-domain task, the main session may assume that domain's role,
   read its skill and agent instructions, and edit its files. This does not permit unrelated cross-domain edits
   or bypass spec requirements.
5. **Return summaries, not dumps.** Handoffs and task reports stay within 40 lines: criteria covered, changes,
   files touched, checks, open questions. Link detailed evidence. Requested document contents are not handoffs.
6. **Per-task briefs and handoffs** go in the session's scratchpad, never in the repo. Durable decisions belong
   in specs and ADRs.

## Spec-driven development

Follow **EVIDENCE → SPEC → PLAN → IMPLEMENT → VERIFY** for new capabilities and changes to observable behavior,
including small single-domain changes. The commands `/spec-new`, `/spec-review`, `/plan`, `/implement`,
`/review` and `/done` carry the procedure; this section is the policy they enforce.

### Specs

- One bounded capability per spec, with a permanent ID `SPEC-XXXX`, in the spec location above.
- Frontmatter: `id`, `title`, `status`, `version`, `owner`, `satisfies`, `depends_on`, `phase`, `plan_status`,
  and the tracker ticket when applicable. <!-- Keep this list identical to the spec template. -->
  Never invent requirement IDs; cite existing IDs or exact source sections. Use an empty `depends_on` when
  appropriate.
- Every acceptance criterion has a permanent `AC-XXXX-NN` ID and Given/When/Then structure, and describes one
  observable behavior: response, stored result, message or rendered UI. Never renumber IDs or use internal call
  counts as acceptance.
- Cover validation failures, permission denials, data-isolation failures, domain conflicts and UI
  loading/empty/error states alongside the happy path.
- Separate **what** from **how**: files, migrations, libraries and sequencing belong in the implementation plan.
- The tracker tracks work and links the spec. Do not keep contradictory copies of acceptance criteria.

### Lifecycle

| Field         | States                                               | Who moves it                                                                                           |
| ------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `status`      | Draft → Review → Approved → Implemented → Superseded | Agents move Draft → Review when `/spec-review` runs. Only the owner moves to Approved and Implemented. |
| `plan_status` | Draft → Approved                                     | `/plan` writes Draft. Only the owner moves to Approved.                                                |

An AI review verdict is a recommendation, not approval. Record approval against the spec version; never infer
it from a ticket status. Only approved criteria may be implemented. Approval does not authorize git actions.

Behavior-preserving refactors, tooling maintenance and editorial changes need no spec: explain why behavior is
unchanged and run the relevant checks. For a bug fix, reference the existing criterion; if expected behavior is
undocumented, specify it and get approval first. Do not retroactively label existing code as approved.

### Plan, implement, verify

- The plan is reviewed by the owner before code is written; approval of a combined spec and plan is enough.
  A dependency spec that is not Implemented is not ready. Mocks are a development aid, never evidence that an
  integration works.
- If implementation exposes a wrong or incomplete spec, pause the affected work, propose a correction, bump the
  spec version and explain it in the changelog. Never change a spec to make faulty code pass.
- Use the real integration environment where database or transaction semantics matter.
- Security-sensitive changes also need focused review of authentication, authorization, data isolation, secrets
  and personal-data exposure. Use a dedicated security reviewer only if one is configured.

### Done

Two different states, never conflated:

- **Task done:** no BLOCKING review items and green checks. SHOULD-FIX items become numbered follow-ups the owner
  picks. `/done` records this result in the spec.
- **Spec Implemented:** every criterion verified, required human review complete, and the owner has accepted the
  behavior on a running system. Only the owner sets it. A partial AC implementation is a partial result.

Finish every task with: spec/version and ACs covered, checks actually run, review findings, remaining gaps and
the proposed commit plan. Passing CI alone does not establish product acceptance.

## Orchestration

For an approved spec or any change touching 2+ domains, the main session orchestrates through `/implement`.
It writes briefs, verifies reports and re-runs every check itself; it does not write production code.
Implementers run in parallel only with non-overlapping files. Small single-domain edits use the ownership
exception above. Creating or changing tracker tickets requires owner authorization.

## What is enforced

Do not call a rule enforced unless an executable check enforces it. <!-- Delete lines for tools not installed. -->

| Enforced by tooling                                                   | How                                                |
| --------------------------------------------------------------------- | -------------------------------------------------- |
| Spec and plan approval, dependencies Implemented, scope block present | `.claude/bin/task-lock.sh start` refuses otherwise |
| Edits limited to the plan's scope while a task is locked              | task lock (`.claude/state/task.json`) + edit hook  |
| No commit, push, branch switch, rebase, merge or reset by agents      | git hooks                                          |
| No AI attribution in commits and PRs                                  | attribution disabled in `.claude/settings.json`    |
| {{formatting, pre-commit checks}}                                     | {{hook or CI job}}                                 |

Manual until tooling is added: AC-to-test coverage, the review verdict, owner approval itself.

## Supporting documents

Reuse existing equivalents before creating a second system. Introduce missing documents only when a task needs
them; do not create an empty documentation tree.

| Artifact                                        | Purpose                                                 |
| ----------------------------------------------- | ------------------------------------------------------- |
| `docs/specs/SPEC-TEMPLATE.md`, `SPEC-XXXX-*.md` | Behavioral contracts and implementation plans           |
| `docs/requirements/traceability.md`             | Requirement → SPEC → AC → test mappings                 |
| `docs/open-questions.md`                        | Unresolved decisions, impact, owner and resolution      |
| `docs/architecture/adr/ADR-XXXX-*.md`           | Architectural decisions, alternatives and consequences  |
| `docs/process/definition-of-done.md`            | Detailed acceptance checklist                           |
| `docs/process/quality-gates.md`                 | Which checks run locally, in CI or through human review |

An ADR becomes accepted only through human approval. Optional commands and agents (for example `/trace`,
`/adr-new`) may not exist: verify before invoking, otherwise do the same steps with the current roles. If a
required role or pipeline is missing, report the blocker and propose a bounded fallback for owner approval.

## Commands

```bash
{{install}}
{{lint}} && {{typecheck}} && {{test}}    # whole repo
{{per-package test command}}
{{integration / e2e command and its requirements, e.g. "needs Docker"}}
{{build step required before typecheck, if any}}
```

{{Linters and formatters per package.}}

## Non-negotiables

<!-- Generic rules first; fill or delete the project-specific ones. The reviewer blocks on every line here. -->

- Shared request/response shapes live **only** in {{shared contracts}}; consumers import them, never redefine.
- Error responses follow {{error format, e.g. `{ error: "<key>", field? }`}} with the status the domain error
  defines; full rules in {{API conventions doc}}.
- Every new user-facing string and error key exists in every supported locale.
- UI uses {{design tokens / design system}} only; no hard-coded values it replaces.
- {{Architecture rule, e.g. "API features follow the slice `modules/<ctx>/<name>/{...}.ts`"}}
- Authorization and data isolation are enforced server-side. UI visibility is not authorization.
  {{Isolation rule, e.g. "Every tenant-scoped table/query carries `tenant_id`."}} Test that one
  {{tenant/account/user}} cannot read or mutate another's data.
- Never hand-edit generated files or lockfiles ({{e.g. `drizzle/meta/**`, `pnpm-lock.yaml`}}); use their generators.
- Never commit secrets or real personal data in fixtures, examples or logs.
- **Never read, create, overwrite, move or delete any `.env*` file**, except `*.example`, not even to inspect a
  value or as a test fixture. Ask the owner for values; for tests, use differently named files in the scratchpad.
  Gitignore-aware searches hide these files: "not found" does not mean they do not exist.
- No destructive database operation and no discarding of unrelated work without explicit owner authorization.
  Describe migration data loss and recovery implications.

## Commits (owner rule)

- **Never commit on your own.** No `git commit`, `push`, branch switch, rebase, merge or reset unless the owner
  explicitly asks at that moment. Spec approval, plan approval and implementation requests are not permission.
- **Always plan commits.** At the end of a task, propose the branch name, exact files to stage and an atomic
  {{commit convention, e.g. conventional}} message, with `[SPEC-XXXX]` when spec-driven plus any required ticket
  reference. Never fabricate an ID. The owner approves or runs it.
- **No AI attribution.** No `Co-Authored-By` trailers or other lines crediting an AI in commit messages or PR
  descriptions. This overrides tool defaults.
