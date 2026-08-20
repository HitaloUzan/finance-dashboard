"""Shared filtering for the sales and customers tables.

Filtering happens in pandas over an in-memory table load, not per-request
DuckDB queries — see docs/decisions.md ADR-002: at 9,994 + 7,043 rows, a
DuckDB round-trip per request adds latency with no benefit over pandas
boolean masking. DuckDB still does the persistence job (built once at
startup from the raw CSVs).
"""

import pandas as pd


def filter_sales(
    df: pd.DataFrame,
    start: str | None = None,
    end: str | None = None,
    region: str | None = None,
    category: str | None = None,
    segment: str | None = None,
) -> pd.DataFrame:
    mask = pd.Series(True, index=df.index)
    if start:
        mask &= df["month"] >= start
    if end:
        mask &= df["month"] <= end
    if region and region != "Todas":
        mask &= df["region"] == region
    if category and category != "Todas":
        mask &= df["category"] == category
    if segment and segment != "Todas":
        mask &= df["segment"] == segment
    return df[mask]


def filter_customers(
    df: pd.DataFrame,
    contract: str | None = None,
    internet: str | None = None,
) -> pd.DataFrame:
    mask = pd.Series(True, index=df.index)
    if contract and contract != "Todas":
        mask &= df["contract"] == contract
    if internet and internet != "Todas":
        mask &= df["internet"] == internet
    return df[mask]
