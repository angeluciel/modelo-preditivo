from sklearn.metrics import average_precision_score, f1_score, recall_score

# Mesmas três métricas na validação cruzada (nomes de scoring do scikit-learn).
CV_SCORING = {"Recall": "recall", "F1": "f1", "PR-AUC": "average_precision"}


def evaluate(pipe, X, y) -> dict[str, float]:
    y_pred = pipe.predict(X)
    y_score = pipe.predict_proba(X)[:, 1]  # probabilidade de aderir
    return {
        "Recall": float(recall_score(y, y_pred, zero_division=0)),
        "F1": float(f1_score(y, y_pred, zero_division=0)),
        "PR-AUC": float(average_precision_score(y, y_score)),
    }
