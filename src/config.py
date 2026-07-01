from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
INTERIM_DATA_DIR = DATA_DIR / "interim"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
MODELS_DIR = PROJECT_ROOT / "models"

RAW_ZIP_PATH = RAW_DATA_DIR / "online_retail.zip"
RAW_EXCEL_PATH = RAW_DATA_DIR / "Online Retail.xlsx"
CLEAN_TRANSACTIONS_PATH = INTERIM_DATA_DIR / "transactions_clean.csv"
FEATURES_PATH = PROCESSED_DATA_DIR / "customer_churn_features.csv"
SCORING_FEATURES_PATH = PROCESSED_DATA_DIR / "latest_customer_features.csv"
PREDICTIONS_PATH = PROCESSED_DATA_DIR / "customer_risk_scores.csv"
PREDICTIONS_PT_PATH = PROCESSED_DATA_DIR / "clientes_priorizados.csv"
METRICS_PATH = REPORTS_DIR / "metrics.json"
FEATURE_IMPORTANCE_PATH = REPORTS_DIR / "feature_importance.csv"
MODEL_PATH = MODELS_DIR / "churn_model.joblib"

ONLINE_RETAIL_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"

CHURN_WINDOW_DAYS = 90
MIN_HISTORY_DAYS = 120
N_SNAPSHOTS = 5
RANDOM_STATE = 42


def ensure_directories() -> None:
    for path in [
        RAW_DATA_DIR,
        INTERIM_DATA_DIR,
        PROCESSED_DATA_DIR,
        REPORTS_DIR,
        FIGURES_DIR,
        MODELS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
