import pandas as pd
from deltalake import DeltaTable

from src.config import (
    GOLD_TABLE,
    ID_COLUMNS,
    LEAKAGE_COLUMNS,
    POSITIVE_CLASS_VALUE,
    TARGET,
)


def load_data() -> tuple[pd.DataFrame, int]:
    """Lê a tabela gold do lakehouse e devolve os dados e a versão Delta lida."""
    table = DeltaTable(GOLD_TABLE)
    return table.to_pandas(engine="datafusion"), table.version()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Prepara a gold para o modelo. Só regras fixas, nenhuma estatística do conjunto."""
    df = df.drop_duplicates()
    df = df.dropna(subset=[TARGET])
    df = df.drop(
        columns=ID_COLUMNS + LEAKAGE_COLUMNS
    )  # sem errors="ignore": nome errado deve falhar
    df[TARGET] = (df[TARGET] == POSITIVE_CLASS_VALUE).astype(int)  # 1 = aderiu
    return df
