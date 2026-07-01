from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import RAW_EXCEL_PATH, RANDOM_STATE, ensure_directories


def generate_sample_transactions(
    n_customers: int = 450,
    start_date: str = "2010-12-01",
    end_date: str = "2011-12-09",
) -> pd.DataFrame:
    rng = np.random.default_rng(RANDOM_STATE)
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)
    countries = ["United Kingdom", "Germany", "France", "Spain", "Portugal", "Netherlands"]
    rows = []
    invoice_id = 100000

    for customer_number in range(n_customers):
        customer_id = str(12000 + customer_number)
        propensity = rng.beta(2, 4)
        n_orders = max(1, rng.poisson(1 + propensity * 8))
        first_offset = int(rng.integers(0, 120))
        order_dates = []

        for order_number in range(n_orders):
            churn_pressure = 1 + propensity * 2.5
            offset = first_offset + int(rng.gamma(shape=order_number + 1, scale=22 * churn_pressure))
            max_days = int((end - start).days)
            order_date = start + pd.DateOffset(days=int(min(offset, max_days)))
            if order_date <= end:
                order_dates.append(order_date + pd.DateOffset(hours=int(rng.integers(8, 20))))

        for order_date in sorted(set(order_dates)):
            invoice_id += 1
            n_lines = int(rng.integers(1, 6))
            country = rng.choice(countries, p=[0.78, 0.06, 0.05, 0.04, 0.03, 0.04])
            for _ in range(n_lines):
                quantity = int(rng.integers(1, 12))
                unit_price = round(float(rng.lognormal(mean=1.8, sigma=0.55)), 2)
                stock_code = str(rng.integers(10000, 99999))
                rows.append(
                    {
                        "InvoiceNo": str(invoice_id),
                        "StockCode": stock_code,
                        "Description": f"Sample product {stock_code}",
                        "Quantity": quantity,
                        "InvoiceDate": order_date,
                        "UnitPrice": unit_price,
                        "CustomerID": customer_id,
                        "Country": country,
                    }
                )

    return pd.DataFrame(rows)


def main() -> None:
    ensure_directories()
    sample = generate_sample_transactions()
    sample.to_excel(RAW_EXCEL_PATH, index=False)
    print(f"Sample dataset saved to {RAW_EXCEL_PATH}")
    print(f"Rows: {len(sample):,} | Customers: {sample['CustomerID'].nunique():,}")


if __name__ == "__main__":
    main()
