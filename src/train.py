"""Treina a referência e os três algoritmos, avalia no teste, gera relatórios e salva o melhor pipeline."""

import argparse
import datetime
import hashlib
import json
import platform
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import ConfusionMatrixDisplay, PrecisionRecallDisplay
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from src.config import (
    GOLD_TABLE,
    LEAKAGE_COLUMNS,
    MAIN_METRIC,
    METADATA_PATH,
    MODEL_PATH,
    NUMERIC_FEATURES,
    RANDOM_STATE,
    SELECTION_METRIC,
    TARGET,
    TEST_SIZE,
)
from src.evaluate import CV_SCORING, evaluate
from src.ingest import clean, load_data
from src.models import REFERENCE, build_models
from src.pipeline import build_pipeline

REPORTS = Path("reports")


def split(df: pd.DataFrame):
    X, y = df.drop(columns=[TARGET]), df[TARGET]
    return train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )


def write_profile(gold: pd.DataFrame) -> None:
    profile = pd.DataFrame(
        {
            "tipo": gold.dtypes.astype(str),
            "% nulos": gold.isna().mean().mul(100).round(2),
        }
    )
    target = gold[TARGET].value_counts(normalize=True).mul(100).round(2).rename("%")
    (REPORTS / "perfil_dados.md").write_text(
        f"# Perfil da tabela gold\n\n{gold.shape[0]} linhas × {gold.shape[1]} colunas\n\n"
        f"{profile.to_markdown()}\n\n## Distribuição do alvo\n\n{target.to_markdown()}\n",
        encoding="utf-8",
    )


def leakage_experiment(gold: pd.DataFrame) -> None:
    """Demonstração: efeito de usar a duração da ligação. Este modelo nunca é salvo."""
    X_train, X_test, y_train, y_test = split(gold.drop_duplicates())
    results = {}
    for label, numeric in [
        ("sem duração (correto)", NUMERIC_FEATURES),
        ("com duração (vazamento)", NUMERIC_FEATURES + LEAKAGE_COLUMNS),
    ]:
        model = HistGradientBoostingClassifier(
            class_weight="balanced", random_state=RANDOM_STATE
        )
        pipe = build_pipeline(model, numeric=numeric).fit(X_train, y_train)
        results[label] = evaluate(pipe, X_test, y_test)
    table = pd.DataFrame(results).T.round(3).to_markdown()
    (REPORTS / "experimento_vazamento.md").write_text(
        f"# Experimento de vazamento (conjunto de teste)\n\n{table}\n", encoding="utf-8"
    )
    print(table)


def main(run_leakage_experiment: bool) -> None:
    REPORTS.mkdir(exist_ok=True)
    gold, gold_version = load_data()
    write_profile(gold)
    X_train, X_test, y_train, y_test = split(clean(gold))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rows, cv_rows, fitted = [], [], {}
    for name, estimator in build_models().items():
        scores = cross_validate(
            build_pipeline(estimator), X_train, y_train, cv=cv, scoring=CV_SCORING
        )
        cv_rows.append(
            {
                "modelo": name,
                **{f"{m} média": scores[f"test_{m}"].mean() for m in CV_SCORING},
                **{f"{m} desvio": scores[f"test_{m}"].std() for m in CV_SCORING},
            }
        )
        pipe = build_pipeline(estimator).fit(X_train, y_train)
        fitted[name] = pipe
        rows.append(
            {"modelo": name, "conjunto": "teste", **evaluate(pipe, X_test, y_test)}
        )
        rows.append(
            {"modelo": name, "conjunto": "treino", **evaluate(pipe, X_train, y_train)}
        )
        print(f"{name}: {rows[-2]}")

    metrics = pd.DataFrame(rows)
    metrics.to_csv(REPORTS / "metricas.csv", index=False)
    cv_table = pd.DataFrame(cv_rows).set_index("modelo")
    cv_table.to_csv(REPORTS / "cv.csv")

    test = (
        metrics[metrics["conjunto"] == "teste"]
        .drop(columns="conjunto")
        .set_index("modelo")
    )
    train = (
        metrics[metrics["conjunto"] == "treino"]
        .drop(columns="conjunto")
        .set_index("modelo")
    )
    # Escolha pela validação cruzada no treino: o teste não participa da decisão.
    best_name = cv_table.drop(index=REFERENCE)[f"{SELECTION_METRIC} média"].idxmax()
    gap = pd.DataFrame({"treino": train[MAIN_METRIC], "teste": test[MAIN_METRIC]})
    gap["diferença"] = gap["treino"] - gap["teste"]
    (REPORTS / "comparacao_teste.md").write_text(
        f"# Comparação dos modelos\n\n## Conjunto de teste\n\n{test.round(3).to_markdown()}\n\n"
        f"Modelo escolhido pela maior {SELECTION_METRIC} média na validação cruzada do treino: **{best_name}**\n\n"
        f"## {MAIN_METRIC}: treino × teste (sobreajuste)\n\n{gap.round(3).to_markdown()}\n\n"
        f"## Validação cruzada no treino (5 folds)\n\n{cv_table.round(3).to_markdown()}\n",
        encoding="utf-8",
    )

    best = fitted[best_name]
    figures = REPORTS / "figuras"
    figures.mkdir(exist_ok=True)
    ConfusionMatrixDisplay.from_estimator(
        best, X_test, y_test, display_labels=["não aderiu", "aderiu"]
    )
    plt.savefig(figures / "matriz_confusao.png", dpi=150, bbox_inches="tight")
    plt.close()
    PrecisionRecallDisplay.from_estimator(best, X_test, y_test, plot_chance_level=True)
    plt.savefig(figures / "curva_pr.png", dpi=150, bbox_inches="tight")
    plt.close()

    Path(MODEL_PATH).parent.mkdir(exist_ok=True)
    joblib.dump(best, MODEL_PATH)
    metadata = {
        "model_name": best_name,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "python_version": platform.python_version(),
        "sklearn_version": sklearn.__version__,
        "gold_table": GOLD_TABLE,
        "gold_version": gold_version,
        "target": TARGET,
        "input_columns": list(X_train.columns),
        "input_dtypes": {col: str(dtype) for col, dtype in X_train.dtypes.items()},
        "random_state": RANDOM_STATE,
        "test_metrics": test.loc[best_name].to_dict(),
        "sha256": hashlib.sha256(Path(MODEL_PATH).read_bytes()).hexdigest(),
    }
    Path(METADATA_PATH).write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Melhor modelo: {best_name}. Salvo em {MODEL_PATH}.")

    if run_leakage_experiment:
        leakage_experiment(gold)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--experimento-vazamento", action="store_true")
    main(parser.parse_args().experimento_vazamento)
