from __future__ import annotations

import json
from typing import Any

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    CLEAN_TRANSACTIONS_PATH,
    FEATURE_IMPORTANCE_PATH,
    FEATURES_PATH,
    METRICS_PATH,
    MODEL_PATH,
    PREDICTIONS_PATH,
    PREDICTIONS_PT_PATH,
    RANDOM_STATE,
    SCORING_FEATURES_PATH,
    ensure_directories,
)
from src.data import load_clean_transactions
from src.evaluate import evaluate_predictions, save_metrics
from src.features import build_training_dataset

TARGET = "churn"
ID_COLUMNS = ["customer_id", "snapshot_date", "first_purchase_at", "last_purchase_at"]
CATEGORICAL_COLUMNS = ["country"]


def load_or_create_features() -> pd.DataFrame:
    ensure_directories()
    if (
        FEATURES_PATH.exists()
        and CLEAN_TRANSACTIONS_PATH.exists()
        and FEATURES_PATH.stat().st_mtime >= CLEAN_TRANSACTIONS_PATH.stat().st_mtime
    ):
        return pd.read_csv(FEATURES_PATH, parse_dates=["snapshot_date", "first_purchase_at", "last_purchase_at"])

    transactions = load_clean_transactions()
    features = build_training_dataset(transactions)
    features.to_csv(FEATURES_PATH, index=False)
    latest_cutoff = max(features["snapshot_date"])
    features[features["snapshot_date"] == latest_cutoff].drop(columns=[TARGET]).to_csv(
        SCORING_FEATURES_PATH,
        index=False,
    )
    return features


def split_temporal(features: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    latest_snapshot = features["snapshot_date"].max()
    train = features[features["snapshot_date"] < latest_snapshot].copy()
    test = features[features["snapshot_date"] == latest_snapshot].copy()
    if train.empty or test.empty:
        raise ValueError("Temporal split failed. At least two snapshot dates are required.")
    return train, test


def feature_columns(features: pd.DataFrame) -> tuple[list[str], list[str]]:
    excluded = set(ID_COLUMNS + [TARGET])
    numeric = [
        column
        for column in features.columns
        if column not in excluded and column not in CATEGORICAL_COLUMNS and pd.api.types.is_numeric_dtype(features[column])
    ]
    categorical = [column for column in CATEGORICAL_COLUMNS if column in features.columns]
    return numeric, categorical


def build_preprocessor(numeric_columns: list[str], categorical_columns: list[str]) -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def build_models(numeric_columns: list[str], categorical_columns: list[str]) -> dict[str, Pipeline]:
    return {
        "logistic_regression": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor(numeric_columns, categorical_columns)),
                (
                    "classifier",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=2000,
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
        "random_forest": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor(numeric_columns, categorical_columns)),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=300,
                        min_samples_leaf=5,
                        class_weight="balanced_subsample",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def _score_for_selection(metrics: dict[str, Any]) -> float:
    return metrics.get("pr_auc") or metrics.get("roc_auc") or metrics.get("f1") or 0


def extract_feature_importance(model: Pipeline) -> pd.DataFrame:
    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]
    feature_names = preprocessor.get_feature_names_out()

    if hasattr(classifier, "feature_importances_"):
        values = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        values = abs(classifier.coef_[0])
    else:
        return pd.DataFrame(columns=["feature", "importance"])

    importance = pd.DataFrame({"feature": feature_names, "importance": values})
    return importance.sort_values("importance", ascending=False).reset_index(drop=True)


def make_risk_band(score: float) -> str:
    if score >= 0.75:
        return "Alto"
    if score >= 0.50:
        return "Médio"
    return "Baixo"


def make_action_recommendation(row: pd.Series) -> str:
    if row["risk_score"] >= 0.75 and row["monetary"] >= row.get("monetary_median", 0):
        return "Priorizar contato consultivo ou oferta personalizada"
    if row["risk_score"] >= 0.75:
        return "Enviar campanha de reativação com incentivo"
    if row["recency_days"] > 60:
        return "Reforçar relacionamento com mensagem segmentada"
    return "Manter em régua de comunicação padrão"


def score_latest_customers(model: Pipeline, features: pd.DataFrame, numeric_columns: list[str], categorical_columns: list[str]) -> pd.DataFrame:
    latest_snapshot = features["snapshot_date"].max()
    scoring = features[features["snapshot_date"] == latest_snapshot].copy()
    model_columns = numeric_columns + categorical_columns
    scoring["risk_score"] = model.predict_proba(scoring[model_columns])[:, 1]
    scoring["risk_band"] = scoring["risk_score"].apply(make_risk_band)
    scoring["monetary_median"] = scoring["monetary"].median()
    scoring["recommended_action"] = scoring.apply(make_action_recommendation, axis=1)
    scoring = scoring.drop(columns=["monetary_median"])
    return scoring.sort_values("risk_score", ascending=False).reset_index(drop=True)


def export_business_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    business = predictions[
        [
            "customer_id",
            "snapshot_date",
            "country",
            "recency_days",
            "frequency",
            "monetary",
            "avg_ticket",
            "risk_score",
            "risk_band",
            "recommended_action",
        ]
    ].copy()
    business["risk_score"] = business["risk_score"] * 100
    return business.rename(
        columns={
            "customer_id": "cliente",
            "snapshot_date": "data_referencia",
            "country": "pais",
            "recency_days": "dias_sem_compra",
            "frequency": "pedidos",
            "monetary": "receita_historica",
            "avg_ticket": "ticket_medio",
            "risk_score": "score_risco_percentual",
            "risk_band": "prioridade",
            "recommended_action": "acao_recomendada",
        }
    )


def main() -> None:
    ensure_directories()
    features = load_or_create_features()
    train, test = split_temporal(features)
    numeric_columns, categorical_columns = feature_columns(features)
    model_columns = numeric_columns + categorical_columns

    models = build_models(numeric_columns, categorical_columns)
    model_results: dict[str, Any] = {}
    fitted_models: dict[str, Pipeline] = {}

    for model_name, model in models.items():
        model.fit(train[model_columns], train[TARGET])
        y_score = model.predict_proba(test[model_columns])[:, 1]
        model_results[model_name] = evaluate_predictions(test[TARGET], y_score)
        fitted_models[model_name] = model

    best_model_name = max(model_results, key=lambda name: _score_for_selection(model_results[name]))
    best_model = fitted_models[best_model_name]
    predictions = score_latest_customers(best_model, features, numeric_columns, categorical_columns)
    business_predictions = export_business_predictions(predictions)
    feature_importance = extract_feature_importance(best_model)

    metrics = {
        "best_model": best_model_name,
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "train_snapshots": sorted(train["snapshot_date"].dt.strftime("%Y-%m-%d").unique().tolist()),
        "test_snapshot": str(test["snapshot_date"].max().date()),
        "target_rate_train": float(train[TARGET].mean()),
        "target_rate_test": float(test[TARGET].mean()),
        "models": model_results,
    }

    save_metrics(metrics, METRICS_PATH)
    predictions.to_csv(PREDICTIONS_PATH, index=False)
    business_predictions.to_csv(PREDICTIONS_PT_PATH, index=False)
    feature_importance.to_csv(FEATURE_IMPORTANCE_PATH, index=False)
    joblib.dump(
        {
            "model": best_model,
            "best_model": best_model_name,
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "metrics": metrics,
        },
        MODEL_PATH,
    )

    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"Model saved to {MODEL_PATH}")
    print(f"Risk scores saved to {PREDICTIONS_PATH}")
    print(f"Business risk list saved to {PREDICTIONS_PT_PATH}")


if __name__ == "__main__":
    main()
