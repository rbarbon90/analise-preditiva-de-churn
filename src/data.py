from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import requests

from src.config import (
    CLEAN_TRANSACTIONS_PATH,
    ONLINE_RETAIL_URL,
    RAW_EXCEL_PATH,
    RAW_ZIP_PATH,
    ensure_directories,
)

COUNTRY_TRANSLATIONS = {
    "Australia": "Austrália",
    "Austria": "Áustria",
    "Bahrain": "Bahrein",
    "Belgium": "Bélgica",
    "Brazil": "Brasil",
    "Canada": "Canadá",
    "Channel Islands": "Ilhas do Canal",
    "Cyprus": "Chipre",
    "Czech Republic": "República Tcheca",
    "Denmark": "Dinamarca",
    "EIRE": "Irlanda",
    "European Community": "Comunidade Europeia",
    "Finland": "Finlândia",
    "France": "França",
    "Germany": "Alemanha",
    "Greece": "Grécia",
    "Hong Kong": "Hong Kong",
    "Iceland": "Islândia",
    "Israel": "Israel",
    "Italy": "Itália",
    "Japan": "Japão",
    "Lebanon": "Líbano",
    "Lithuania": "Lituânia",
    "Malta": "Malta",
    "Netherlands": "Países Baixos",
    "Norway": "Noruega",
    "Poland": "Polônia",
    "Portugal": "Portugal",
    "RSA": "África do Sul",
    "Saudi Arabia": "Arábia Saudita",
    "Singapore": "Singapura",
    "Spain": "Espanha",
    "Sweden": "Suécia",
    "Switzerland": "Suíça",
    "USA": "Estados Unidos",
    "United Arab Emirates": "Emirados Árabes Unidos",
    "United Kingdom": "Reino Unido",
    "Unspecified": "Não especificado",
    "Unknown": "Desconhecido",
}


def translate_country(country: object) -> str:
    country_name = str(country)
    return COUNTRY_TRANSLATIONS.get(country_name, country_name)


def download_online_retail(force: bool = False) -> Path:
    """Download and extract the Online Retail dataset from UCI."""
    ensure_directories()

    if RAW_EXCEL_PATH.exists() and not force:
        return RAW_EXCEL_PATH

    response = requests.get(ONLINE_RETAIL_URL, timeout=120)
    response.raise_for_status()
    RAW_ZIP_PATH.write_bytes(response.content)

    with zipfile.ZipFile(RAW_ZIP_PATH) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".xlsx")]
        if not members:
            raise FileNotFoundError("No .xlsx file was found in the UCI archive.")
        archive.extract(members[0], RAW_EXCEL_PATH.parent)
        extracted_path = RAW_EXCEL_PATH.parent / members[0]
        if extracted_path != RAW_EXCEL_PATH:
            extracted_path.replace(RAW_EXCEL_PATH)

    return RAW_EXCEL_PATH


def load_raw_transactions(path: Path = RAW_EXCEL_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            "Raw dataset not found. Run `poetry run download-data` or place "
            "`Online Retail.xlsx` in data/raw."
        )
    return pd.read_excel(path)


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    required_columns = {
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country",
    }
    missing = required_columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {sorted(missing)}")

    clean = df.copy()
    clean["InvoiceNo"] = clean["InvoiceNo"].astype(str)
    clean["InvoiceDate"] = pd.to_datetime(clean["InvoiceDate"], errors="coerce")
    clean = clean.dropna(subset=["CustomerID", "InvoiceDate"])
    clean = clean[~clean["InvoiceNo"].str.upper().str.startswith("C")]
    clean = clean[(clean["Quantity"] > 0) & (clean["UnitPrice"] > 0)]

    clean["CustomerID"] = clean["CustomerID"].astype(int).astype(str)
    clean["StockCode"] = clean["StockCode"].astype(str)
    clean["Country"] = clean["Country"].fillna("Unknown").astype(str).map(translate_country)
    clean["Description"] = clean["Description"].fillna("Unknown").astype(str)
    clean["Revenue"] = clean["Quantity"] * clean["UnitPrice"]

    return clean.sort_values("InvoiceDate").reset_index(drop=True)


def load_clean_transactions(force: bool = False) -> pd.DataFrame:
    ensure_directories()
    if CLEAN_TRANSACTIONS_PATH.exists() and not force:
        return pd.read_csv(CLEAN_TRANSACTIONS_PATH, parse_dates=["InvoiceDate"])

    raw = load_raw_transactions()
    clean = clean_transactions(raw)
    clean.to_csv(CLEAN_TRANSACTIONS_PATH, index=False)
    return clean


def main() -> None:
    path = download_online_retail(force=True)
    clean = clean_transactions(load_raw_transactions(path))
    CLEAN_TRANSACTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_TRANSACTIONS_PATH, index=False)
    print(f"Dataset downloaded to {path}")
    print(f"Clean transactions saved to {CLEAN_TRANSACTIONS_PATH}")
    print(f"Rows after cleaning: {len(clean):,}")


if __name__ == "__main__":
    main()
