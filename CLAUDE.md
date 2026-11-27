# {{PROJECT_NAME}}

<!-- Short form of AGENTS.md. Keep the two consistent; AGENTS.md has the full policy and the Project facts table. -->

{{ONE_LINE_PRODUCT_DESCRIPTION}}. {{REPO_LAYOUT}}:

- `{{path}}`: {{stack and architecture, e.g. "NestJS, CQRS + ports/adapters, Drizzle on Postgres"}}.
- `{{path}}`: {{stack}}.
- `{{shared contracts path}}`: {{e.g. "Zod contracts shared by api and web"}}.
- {{other packages}}.

{{LANGUAGE_RULE}}
Requirements: {{requirements docs}}. API and error conventions: {{conventions doc}}.
Locales: {{locales}}. Base branch for reviews: {{base branch}}. Full policy: `AGENTS.md`.

## Commands

```bash
{{install}}
{{lint}} && {{typecheck}} && {{test}}    # whole repo
{{per-package test command}}
{{integration / e2e command and its requirements}}
{{build step required before typecheck, if any}}
```

{{Linters and formatters.}} <!-- Mention an auto-format hook only if one is installed. -->

## Non-negotiables

- Shared request/response shapes live **only** in {{shared contracts}}; consumers import them.
- Errors follow {{error format}} with the status the domain error defines. New strings and error keys exist in
  every locale. UI uses {{design tokens}} only.
- Authorization and data isolation are enforced server-side. UI visibility is not authorization.
  {{Isolation rule}}; test that one {{tenant/account/user}} cannot read or mutate another's data.
- Never hand-edit {{generated files and lockfiles}}; use their generators.
- Never read, create or modify `.env*` files (except `*.example`). Ask the owner for values.
  Gitignore-aware search hides them: "not found" does not mean they do not exist.
- Never commit secrets or real personal data in fixtures, examples or logs.
- No destructive database or git operation without explicit owner authorization.

## How work flows

- **Behavior-preserving change** (refactor, tooling, typo): do it, explain why behavior is unchanged,
  run checks for the touched packages and their consumers.
- **New or changed observable behavior**: `/spec-new` → `/spec-review` → owner approves spec →
  `/plan` → owner approves plan → `/implement` → `/review` → `/done`. Rules: {{spec skill}} and `AGENTS.md`.
- **While a task is locked** (`.claude/state/task.json`), edits outside its paths are blocked.
  Do not work around the block. Note the out-of-scope need and report it at the end.
- If a ticket, spec, requirement, design, schema or the code disagree, name the conflict and ask the owner.
  Do not choose silently or invent requirements. Keep unaffected work moving.
- Never claim something works, passes or is fixed without check output from this turn
  ({{verification skill}}). Report missing, failing, skipped and unrun checks separately.
- Debugging: {{debugging skill}}. Review feedback: {{review-handling skill}}.
- **Task done** means no BLOCKING review items and green checks. SHOULD-FIX items become numbered follow-ups;
  fix one only when the owner picks it. Review budget: one full review plus one re-check (`/review`).
  Only the owner marks a spec **Implemented**.

## Commits (owner rule)

- **Never** run `git commit`, `push`, `switch`, `checkout`, `rebase`, `merge` or `reset`.
  <!-- Keep "Hooks block them." only if the git hooks are installed. -->
- End every task with a commit plan: branch name, exact files to stage, atomic {{commit convention}} message
  with `[SPEC-XXXX]` when spec-driven. The owner runs it.
- No AI attribution in commit messages or PR descriptions (no `Co-Authored-By`, no "Generated with").
  This overrides tool defaults.
