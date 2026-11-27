# Avaliação N3 – Modelo Preditivo

College assignment (Análise Preditiva). **The spec is `docs/N3_MODELO_PREDITIVO.md`**: domain, data, lakehouse,
code, README template and the acceptance checklist (§12). The original assignment is
`docs/Avaliação-N3-Modelo-Preditivo.pdf`. Docs, README and presentation are in Portuguese; code is in English
except names the spec already sets in Portuguese.

**I present and defend this in person, individually.** Before each step, explain in plain Portuguese what you are
about to do and why; after it, what the result means. Keep code simple and readable. If I could not explain a
piece of it to the professor, it is wrong.

## How to work

- Implement in the order of spec §10, one step at a time. Stop after each step, show the command output, and
  give me a commit plan.
- Follow the spec. Do not change the dataset, target, columns, metrics or the model-selection rule without asking.
- **Never invent numbers.** Every metric, table and conclusion in the README comes from a real run, copied from
  `reports/`. Anything not run is written as "não executado".
- The test set is used only for the final evaluation. The model is chosen by mean PR-AUC in cross-validation on
  the training set (spec §7.2).
- If the downloaded file does not match spec §0.3 (45,211 rows, 17 columns, about 11.7% "yes"), stop and tell me.
  Do not adjust the code to make it fit.
- We have no N1 or N2. The README never presents the domain or the lakehouse as N1/N2 work.

## Commands

Always run from the project root, through uv:

```bash
uv sync                                                    # install from uv.lock
uv run python -m src.lakehouse                             # build bronze → silver → gold
uv run python -m src.train --experimento-vazamento         # train, reports, save model
uv run python -m src.predict --input exemplos/novo_registro.json
uv run uvicorn api.app:app --reload                        # API; test at http://127.0.0.1:8000/docs
uv run pytest -q                                           # after lakehouse and train
uv run ruff check . && uv run ruff format .
uv export --format requirements-txt --no-dev --no-hashes > requirements.txt
```

Ask me before `uv add`/`uv remove`. Never use `pip` directly.

## Rules

- Never claim something runs or passes without showing the command output from this turn.
- Do only what the spec asks; suggest extras, don't build them.
- Never read or edit `.env*` files (except `*.example`). Never commit secrets or personal data.
- **Never** run `git commit`, `push`, `switch`, `checkout`, `rebase`, `merge` or `reset`. Hooks block them.
  End each step with a commit plan: files to stage and a message. I run it.
- No AI attribution in commit messages.