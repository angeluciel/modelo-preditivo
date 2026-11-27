from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.config import CATEGORICAL_FEATURES, NUMERIC_FEATURES
from src.features import add_features


def build_preprocessor(
    numeric=NUMERIC_FEATURES, categorical=CATEGORICAL_FEATURES
) -> Pipeline:
    numeric_steps = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_steps = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    columns = ColumnTransformer(
        [
            ("num", numeric_steps, list(numeric)),
            ("cat", categorical_steps, list(categorical)),
        ]
    )
    return Pipeline(
        [
            ("features", FunctionTransformer(add_features)),
            ("columns", columns),
        ]
    )


def build_pipeline(
    estimator, numeric=NUMERIC_FEATURES, categorical=CATEGORICAL_FEATURES
) -> Pipeline:
    return Pipeline(
        [("pre", build_preprocessor(numeric, categorical)), ("model", estimator)]
    )
