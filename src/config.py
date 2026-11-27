RANDOM_STATE = 42
TEST_SIZE = 0.2

GOLD_TABLE = "lakehouse/gold/contatos_campanha"
TARGET = "aderiu"
POSITIVE_CLASS_VALUE = 1  # a gold já traz o alvo como 0/1

ID_COLUMNS: list[str] = []
LEAKAGE_COLUMNS = ["duracao_ligacao_seg"]  # conhecida só depois da ligação
NUMERIC_FEATURES = [
    "idade",
    "saldo_medio_anual",
    "dia_contato",
    "contatos_campanha",
    "dias_desde_contato_anterior",
    "contatos_anteriores",
    "contatado_antes",  # derivado (features.py)
    "saldo_negativo",  # derivado (features.py)
]
CATEGORICAL_FEATURES = [
    "profissao",
    "estado_civil",
    "escolaridade",
    "inadimplente",
    "financiamento_imobiliario",
    "emprestimo_pessoal",
    "tipo_contato",
    "mes_contato",
    "resultado_campanha_anterior",
]

MAIN_METRIC = "Recall"  # métrica do erro mais caro (falso negativo)
SELECTION_METRIC = "PR-AUC"  # escolha do modelo: média na validação cruzada do treino
MODEL_PATH = "models/modelo.joblib"
METADATA_PATH = "models/metadata.json"
