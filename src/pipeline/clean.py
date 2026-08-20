"""Normalize both raw datasets into the column shapes the business logic and
API expect. Mirrors the column-detection logic from the original prototype
(`dashboard-orla-varejo.html`'s `findKey`), but resolved once at ETL time
server-side instead of per-page-render client-side.
"""

import pandas as pd

SALES_COLUMNS = {
    "Order Date": "date",
    "Sales": "sales",
    "Profit": "profit",
    "Quantity": "qty",
    "Category": "category",
    "Sub-Category": "subcategory",
    "Region": "region",
    "Segment": "segment",
    "Product Name": "product",
    "Discount": "discount",
}


def clean_sales(df: pd.DataFrame) -> pd.DataFrame:
    df = df[list(SALES_COLUMNS.keys())].rename(columns=SALES_COLUMNS).copy()
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y")
    df["month"] = df["date"].dt.strftime("%Y-%m")
    return df


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    out = pd.DataFrame(
        {
            "contract": df["Contract"],
            "internet": df["InternetService"],
            "tenure": df["tenure"].astype(int),
            "monthly": df["MonthlyCharges"].astype(float),
            "churn": df["Churn"].map({"Yes": True, "No": False}),
        }
    )
    return out
