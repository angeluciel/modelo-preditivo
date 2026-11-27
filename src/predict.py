import argparse
import hashlib
import json
import warnings
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from src.config import METADATA_PATH, MODEL_PATH


def load_model():
    metadata = json.loads(Path(METADATA_PATH).read_text(encoding="utf-8"))
    digest = hashlib.sha256(Path(MODEL_PATH).read_bytes()).hexdigest()
    if digest != metadata["sha256"]:
        raise RuntimeError(
            "modelo.joblib não confere com o hash do metadata.json. Não carregue."
        )
    if sklearn.__version__ != metadata["sklearn_version"]:
        warnings.warn(
            f"Modelo salvo com scikit-learn {metadata['sklearn_version']}, "
            f"ambiente atual tem {sklearn.__version__}."
        )
    # joblib usa pickle: carregar executa código. Só carregue arquivos gerados por você ou de fonte confiável.
    return joblib.load(MODEL_PATH), metadata


def predict_one(pipe, metadata: dict, record: dict) -> dict:
    X_new = pd.DataFrame([record], columns=metadata["input_columns"])
    prediction = int(pipe.predict(X_new)[0])
    probability = float(pipe.predict_proba(X_new)[0, 1])
    return {
        "predicao": prediction,
        "aderiu": prediction == 1,
        "probabilidade_aderir": round(probability, 4),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="JSON com um cliente novo")
    args = parser.parse_args()
    pipe, metadata = load_model()
    record = json.loads(Path(args.input).read_text(encoding="utf-8"))
    print(json.dumps(predict_one(pipe, metadata, record), ensure_ascii=False, indent=2))
