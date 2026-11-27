# Avaliação N3 – Modelo Preditivo

College assignment (Análise Preditiva): a predictive model built on the problem domain from N1 and the data
repository from N2. The assignment is `docs/Avaliação-N3-Modelo-Preditivo.pdf`; its rubric below is the spec.
Docs and presentation are in Portuguese; code is in English.

**I present and defend this in person, individually.** Before each step, explain in plain Portuguese what you
are about to do and why, and after it, what the result means. Prefer simple, readable code over clever code.
If I could not explain a piece of it to the professor, it is wrong.

## Stack

Python via **uv**. pandas, scikit-learn, joblib. Notebooks run in VS Code with the `.venv` kernel.

```bash
uv sync                          # install everything from uv.lock
uv add <pkg>                     # add a library (ask me first)
uv run ruff check . && uv run ruff format .
uv run pytest
uv run python predict.py
uv export --format requirements-txt --no-dev --no-hashes > requirements.txt
```

## Layout

- `docs/`: assignment, my N1/N2 material.
- `data/`: raw data (gitignored).
- `notebooks/01_pipeline.ipynb`: items 1 and 2. `notebooks/02_modelagem.ipynb`: item 3.
- `models/pipeline.joblib`, `predict.py` (or `app.py` with Streamlit), `requirements.txt`: item 4.
- `tests/test_predict.py`: loads the saved pipeline and predicts on a new row.

## Rubric checklist (the spec)

1. **Domínio (1,0):** problem, prediction goal, target variable; classification or regression; which model error
   costs more in this domain. Take these from my N1 material; never invent them.
2. **Pipeline (2,0):** from the N2 repository: ingestion, cleaning, feature engineering, split. Leakage: no feature
   that only exists after the outcome; all preprocessing inside a scikit-learn `Pipeline`, fit only on training data.
3.1 **Treino e teste (2,0):** at least three different algorithms plus `DummyClassifier`/`DummyRegressor`. State the
   protocol: train/test split (`stratify` for classification) or cross-validation, and the `random_state`.
   Results on the test set; train metrics only to discuss overfitting.
3.2 **Métricas (2,0):** three metrics justified by the cost of error. Classification: at least one of F1, balanced
   accuracy, MCC or PR-AUC. Regression: MSE and RMSE count as one. For each: what it measures and how it is
   computed, its range and what is good, why it fits this problem.
3.3 **Comparação (1,0):** one table, all models and the baseline, three metrics, test set. Pick the best and justify
   it with the metrics and the domain.
4. **Deploy (2,0):** save the whole pipeline (preprocessing + model) with joblib; load it and predict on a new row
   via script or Streamlit; `requirements.txt` with versions; note that pickle/joblib files must only be loaded
   from trusted sources.

## Rules

- Never claim something runs or passes without showing the command output from this turn.
- Ask before adding libraries. Do only what the rubric asks; suggest extras, don't build them.
- Never read or edit `.env*` files (except `*.example`). Never commit secrets or personal data.
- **Never** run `git commit`, `push`, `switch`, `checkout`, `rebase`, `merge` or `reset`. Hooks block them.
  End each task with a commit plan: files to stage and a message. I run it.
- No AI attribution in commit messages.