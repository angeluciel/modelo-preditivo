import json
from pathlib import Path

from sklearn.pipeline import Pipeline

from src.config import LEAKAGE_COLUMNS, TARGET
from src.ingest import clean, load_data
from src.predict import load_model, predict_one


def test_alvo_e_vazamento_fora_das_entradas():
    gold, _ = load_data()
    X = clean(gold).drop(columns=[TARGET])
    assert TARGET not in X.columns
    assert not set(LEAKAGE_COLUMNS) & set(X.columns)


def test_modelo_salvo_e_pipeline_completo():
    pipe, metadata = load_model()
    assert isinstance(pipe, Pipeline)
    assert "pre" in pipe.named_steps
    assert not set(LEAKAGE_COLUMNS) & set(metadata["input_columns"])


def test_predicao_de_cliente_novo():
    pipe, metadata = load_model()
    record = json.loads(Path("exemplos/novo_registro.json").read_text(encoding="utf-8"))
    result = predict_one(pipe, metadata, record)
    assert result["predicao"] in (0, 1)
    assert 0.0 <= result["probabilidade_aderir"] <= 1.0
