from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def _safe_metric(metric_fn, y_true: pd.Series, y_score: np.ndarray | pd.Series) -> float | None:
    if pd.Series(y_true).nunique() < 2:
        return None
    return float(metric_fn(y_true, y_score))


def top_k_metrics(y_true: pd.Series, y_score: np.ndarray | pd.Series, cutoffs: tuple[float, ...] = (0.1, 0.2, 0.3)) -> dict[str, Any]:
    evaluation = pd.DataFrame({"actual": y_true.to_numpy(), "score": np.asarray(y_score)})
    evaluation = evaluation.sort_values("score", ascending=False).reset_index(drop=True)
    positives = evaluation["actual"].sum()
    base_rate = evaluation["actual"].mean()

    metrics: dict[str, Any] = {}
    for cutoff in cutoffs:
        n_selected = max(1, int(np.ceil(len(evaluation) * cutoff)))
        selected = evaluation.head(n_selected)
        precision_at_k = selected["actual"].mean()
        recall_at_k = selected["actual"].sum() / positives if positives else 0
        lift_at_k = precision_at_k / base_rate if base_rate else 0

        pct_label = int(cutoff * 100)
        metrics[f"top_{pct_label}_percent"] = {
            "selected_customers": int(n_selected),
            "precision": float(precision_at_k),
            "recall": float(recall_at_k),
            "lift": float(lift_at_k),
        }

    return metrics


def evaluate_predictions(y_true: pd.Series, y_score: np.ndarray | pd.Series, threshold: float = 0.5) -> dict[str, Any]:
    y_pred = (np.asarray(y_score) >= threshold).astype(int)
    labels = [0, 1]
    matrix = confusion_matrix(y_true, y_pred, labels=labels)

    return {
        "threshold": threshold,
        "roc_auc": _safe_metric(roc_auc_score, y_true, y_score),
        "pr_auc": _safe_metric(average_precision_score, y_true, y_score),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "confusion_matrix": {
            "tn": int(matrix[0, 0]),
            "fp": int(matrix[0, 1]),
            "fn": int(matrix[1, 0]),
            "tp": int(matrix[1, 1]),
        },
        "top_k": top_k_metrics(y_true, y_score),
    }


def save_metrics(metrics: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    from src.config import METRICS_PATH

    if not METRICS_PATH.exists():
        raise FileNotFoundError("Metrics file not found. Run `poetry run train-model` first.")

    print(METRICS_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
