import pandas as pd

from src.features import build_training_dataset
from src.sample_data import generate_sample_transactions


def test_build_training_dataset_has_target_and_snapshots():
    sample = generate_sample_transactions(n_customers=80)
    sample["InvoiceDate"] = pd.to_datetime(sample["InvoiceDate"])
    sample["Revenue"] = sample["Quantity"] * sample["UnitPrice"]

    features = build_training_dataset(sample)

    assert not features.empty
    assert "churn" in features.columns
    assert features["snapshot_date"].nunique() >= 2
    assert set(features["churn"].unique()).issubset({0, 1})
