from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import (
    CHURN_WINDOW_DAYS,
    FEATURES_PATH,
    MIN_HISTORY_DAYS,
    N_SNAPSHOTS,
    SCORING_FEATURES_PATH,
    ensure_directories,
)
from src.data import load_clean_transactions


def _mode_or_unknown(series: pd.Series) -> str:
    mode = series.mode(dropna=True)
    return str(mode.iloc[0]) if not mode.empty else "Unknown"


def _invoice_level(transactions: pd.DataFrame) -> pd.DataFrame:
    return (
        transactions.groupby(["CustomerID", "InvoiceNo"], as_index=False)
        .agg(
            InvoiceDate=("InvoiceDate", "max"),
            order_value=("Revenue", "sum"),
            order_items=("Quantity", "sum"),
        )
        .sort_values(["CustomerID", "InvoiceDate"])
    )


def make_customer_features(
    transactions: pd.DataFrame,
    cutoff_date: pd.Timestamp,
    churn_window_days: int = CHURN_WINDOW_DAYS,
    include_target: bool = True,
) -> pd.DataFrame:
    cutoff_date = pd.Timestamp(cutoff_date)
    past = transactions[transactions["InvoiceDate"] <= cutoff_date].copy()
    if past.empty:
        return pd.DataFrame()

    invoices = _invoice_level(past)
    customer = past.groupby("CustomerID").agg(
        first_purchase_at=("InvoiceDate", "min"),
        last_purchase_at=("InvoiceDate", "max"),
        frequency=("InvoiceNo", "nunique"),
        total_items=("Quantity", "sum"),
        unique_products=("StockCode", "nunique"),
        monetary=("Revenue", "sum"),
        avg_unit_price=("UnitPrice", "mean"),
        country=("Country", _mode_or_unknown),
    )

    invoice_agg = invoices.groupby("CustomerID").agg(
        avg_ticket=("order_value", "mean"),
        max_ticket=("order_value", "max"),
        avg_items_per_order=("order_items", "mean"),
    )

    intervals = (
        invoices.assign(previous_order=lambda data: data.groupby("CustomerID")["InvoiceDate"].shift(1))
        .assign(days_between_orders=lambda data: (data["InvoiceDate"] - data["previous_order"]).dt.days)
        .groupby("CustomerID")["days_between_orders"]
        .mean()
        .rename("avg_days_between_orders")
    )

    features = customer.join(invoice_agg, how="left").join(intervals, how="left")
    features["snapshot_date"] = cutoff_date.normalize()
    features["recency_days"] = (cutoff_date - features["last_purchase_at"]).dt.days
    features["tenure_days"] = (cutoff_date - features["first_purchase_at"]).dt.days.clip(lower=0)
    features["orders_per_month"] = features["frequency"] / np.maximum(features["tenure_days"] / 30, 1)
    features["items_per_product"] = features["total_items"] / features["unique_products"].replace(0, np.nan)
    features["avg_days_between_orders"] = features["avg_days_between_orders"].fillna(
        features["tenure_days"].where(features["frequency"] > 1, features["recency_days"])
    )
    features["items_per_product"] = features["items_per_product"].fillna(0)
    features["customer_id"] = features.index.astype(str)

    if include_target:
        horizon_end = cutoff_date + pd.DateOffset(days=int(churn_window_days))
        future = transactions[
            (transactions["InvoiceDate"] > cutoff_date) & (transactions["InvoiceDate"] <= horizon_end)
        ]
        repurchased = set(future["CustomerID"].astype(str))
        features["churn"] = (~features["customer_id"].isin(repurchased)).astype(int)

    ordered_columns = [
        "customer_id",
        "snapshot_date",
        "country",
        "recency_days",
        "frequency",
        "monetary",
        "avg_ticket",
        "max_ticket",
        "total_items",
        "avg_items_per_order",
        "unique_products",
        "items_per_product",
        "avg_unit_price",
        "tenure_days",
        "orders_per_month",
        "avg_days_between_orders",
        "first_purchase_at",
        "last_purchase_at",
    ]
    if include_target:
        ordered_columns.append("churn")

    return features.reset_index(drop=True)[ordered_columns]


def make_snapshot_dates(
    transactions: pd.DataFrame,
    churn_window_days: int = CHURN_WINDOW_DAYS,
    min_history_days: int = MIN_HISTORY_DAYS,
    n_snapshots: int = N_SNAPSHOTS,
) -> list[pd.Timestamp]:
    min_date = transactions["InvoiceDate"].min().normalize()
    max_date = transactions["InvoiceDate"].max().normalize()
    earliest = min_date + pd.DateOffset(days=int(min_history_days))
    latest = max_date - pd.DateOffset(days=int(churn_window_days))
    if latest <= earliest:
        raise ValueError("Not enough time span to create temporal churn snapshots.")

    dates = pd.date_range(earliest, latest, periods=n_snapshots)
    return [pd.Timestamp(date).normalize() for date in dates]


def build_training_dataset(transactions: pd.DataFrame) -> pd.DataFrame:
    snapshots = make_snapshot_dates(transactions)
    frames = [make_customer_features(transactions, snapshot) for snapshot in snapshots]
    features = pd.concat(frames, ignore_index=True)
    return features.dropna(subset=["churn"]).reset_index(drop=True)


def main() -> None:
    ensure_directories()
    transactions = load_clean_transactions()
    training = build_training_dataset(transactions)
    latest_cutoff = max(training["snapshot_date"])
    scoring = training[training["snapshot_date"] == latest_cutoff].drop(columns=["churn"]).copy()

    training.to_csv(FEATURES_PATH, index=False)
    scoring.to_csv(SCORING_FEATURES_PATH, index=False)

    print(f"Training features saved to {FEATURES_PATH}")
    print(f"Latest scoring features saved to {SCORING_FEATURES_PATH}")
    print(f"Rows: {len(training):,} | Customers in latest snapshot: {len(scoring):,}")


if __name__ == "__main__":
    main()
