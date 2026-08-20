"""Data ingestion for the two source datasets this dashboard reads.

SuperStore feeds DRE, Metas, and Produtos. Telco Customer Churn feeds
Churn por Classe (using `Contract` as the "classe" — see docs/decisions.md).
"""

from pathlib import Path

import pandas as pd

DATA_RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
SALES_PATH = DATA_RAW / "Sample - Superstore.csv"
CUSTOMERS_PATH = DATA_RAW / "WA_Fn-UseC_-Telco-Customer-Churn.csv"


def load_sales_raw(path: Path = SALES_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Copy it from Downloads\\Datasets\\SuperStore\\ into data/raw/."
        )
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        # the Kaggle "Sample - Superstore" CSV ships as Windows-1252, not UTF-8
        return pd.read_csv(path, encoding="latin-1")


def load_customers_raw(path: Path = CUSTOMERS_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Copy it from Downloads\\Datasets\\Telco Customer Churn\\ "
            "into data/raw/."
        )
    return pd.read_csv(path)
