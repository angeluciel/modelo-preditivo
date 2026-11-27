import pandas as pd


def add_features(X: pd.DataFrame) -> pd.DataFrame:
    """Atributos derivados linha a linha. Não usa estatísticas do conjunto, então não vaza."""
    X = X.copy()
    nunca_contatado = X["dias_desde_contato_anterior"] == -1
    X["contatado_antes"] = (~nunca_contatado).astype(int)
    # -1 é um código ("nunca contatado"), não um número de dias: vira vazio e o imputer do pipeline preenche.
    X["dias_desde_contato_anterior"] = X["dias_desde_contato_anterior"].mask(
        nunca_contatado
    )
    X["saldo_negativo"] = (X["saldo_medio_anual"] < 0).astype(int)
    return X
