"""Constrói o Data Lakehouse local (Delta Lake, arquitetura medalhão): CSV da UCI -> bronze -> silver -> gold."""

import datetime
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
from deltalake import DeltaTable, write_deltalake

from src.config import GOLD_TABLE

RAW_CSV = Path("data/raw/bank-full.csv")
UCI_ZIP_URL = "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
BRONZE_TABLE = "lakehouse/bronze/bank_marketing"
SILVER_TABLE = "lakehouse/silver/contatos"

INT_COLUMNS = ["age", "balance", "day", "duration", "campaign", "pdays", "previous"]
MONTHS = [
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
]
GOLD_COLUMNS = {
    "age": "idade",
    "job": "profissao",
    "marital": "estado_civil",
    "education": "escolaridade",
    "default": "inadimplente",
    "balance": "saldo_medio_anual",
    "housing": "financiamento_imobiliario",
    "loan": "emprestimo_pessoal",
    "contact": "tipo_contato",
    "day": "dia_contato",
    "month": "mes_contato",
    "duration": "duracao_ligacao_seg",
    "campaign": "contatos_campanha",
    "pdays": "dias_desde_contato_anterior",
    "previous": "contatos_anteriores",
    "poutcome": "resultado_campanha_anterior",
    "y": "aderiu",
}


def _find_in_zip(data: bytes, filename: str) -> bytes | None:
    """Procura um arquivo pelo nome dentro de um zip, inclusive em zips aninhados."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for member in archive.namelist():
            name = Path(member).name
            if name == filename:
                return archive.read(member)
            if name.endswith(".zip"):
                found = _find_in_zip(archive.read(member), filename)
                if found is not None:
                    return found
    return None


def download_raw() -> None:
    """Baixa o bank-full.csv da UCI, a menos que ele já esteja em data/raw."""
    if RAW_CSV.exists():
        return
    with urllib.request.urlopen(UCI_ZIP_URL, timeout=120) as response:
        content = _find_in_zip(response.read(), RAW_CSV.name)
    if content is None:
        raise RuntimeError(
            f"{RAW_CSV.name} não encontrado no zip. Baixe manualmente e salve em {RAW_CSV}."
        )
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    RAW_CSV.write_bytes(content)


def build_bronze() -> int:
    """Bronze: o CSV como chegou, tudo como texto, mais colunas de linhagem."""
    df = pd.read_csv(RAW_CSV, sep=";", dtype=str)
    df["_arquivo_origem"] = RAW_CSV.name
    df["_ingerido_em"] = datetime.datetime.now(datetime.UTC).isoformat(
        timespec="seconds"
    )
    write_deltalake(BRONZE_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return len(df)


def build_silver() -> dict[str, int]:
    """Silver: tipos corretos, texto padronizado, sem duplicatas, regras de qualidade aplicadas."""
    df = (
        DeltaTable(BRONZE_TABLE)
        .to_pandas(engine="datafusion")
        .drop(columns=["_arquivo_origem", "_ingerido_em"])
    )
    for col in df.columns:
        if col in INT_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = df[col].str.strip().str.lower()

    rows_before = len(df)
    df = df.drop_duplicates()
    duplicates = rows_before - len(df)

    valid = (
        df[INT_COLUMNS].notna().all(axis=1)
        & df["y"].isin(["yes", "no"])
        & df["month"].isin(MONTHS)
        & df["age"].between(18, 100)
        & df["day"].between(1, 31)
        & (df["duration"] >= 0)
        & (df["campaign"] >= 1)
        & (df["previous"] >= 0)
        & ((df["pdays"] == -1) | (df["pdays"] >= 0))
    )
    invalid = int((~valid).sum())
    df = df[valid].astype({col: "int64" for col in INT_COLUMNS})
    write_deltalake(SILVER_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return {
        "duplicadas_removidas": duplicates,
        "invalidas_removidas": invalid,
        "linhas_silver": len(df),
    }


def build_gold() -> pd.DataFrame:
    """Gold: camada de negócio, nomes em português e alvo 0/1."""
    df = (
        DeltaTable(SILVER_TABLE)
        .to_pandas(engine="datafusion")
        .rename(columns=GOLD_COLUMNS)
    )
    df["aderiu"] = (df["aderiu"] == "yes").astype("int64")
    write_deltalake(GOLD_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return df


def main() -> None:
    download_raw()
    bronze_rows = build_bronze()
    silver = build_silver()
    gold = build_gold()
    versions = {
        table: DeltaTable(table).version()
        for table in (BRONZE_TABLE, SILVER_TABLE, GOLD_TABLE)
    }

    report = "\n".join(
        [
            "# Lakehouse: resumo da carga",
            "",
            f"- Arquivo de origem: `{RAW_CSV}`",
            f"- Bronze: {bronze_rows} linhas",
            (
                f"- Silver: {silver['linhas_silver']} linhas "
                f"({silver['duplicadas_removidas']} duplicadas e {silver['invalidas_removidas']} inválidas removidas)"
            ),
            f"- Gold: {len(gold)} linhas × {gold.shape[1]} colunas; adesão = {gold['aderiu'].mean():.1%}",
            "- Esperado (UCI): 45.211 linhas e cerca de 11,7% de adesão",
            "",
            "Versões Delta: "
            + ", ".join(
                f"`{table}` = v{version}" for table, version in versions.items()
            ),
            "",
        ]
    )
    Path("reports").mkdir(exist_ok=True)
    Path("reports/lakehouse.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
