"""DuckDB warehouse — same role as Project 3's: a local, zero-setup stand-in
for BigQuery (see docs/decisions.md ADR-002). Two tables: `sales`
(SuperStore) and `customers` (Telco), queried directly by the API layer with
SQL `WHERE` clauses built from request filters.
"""

from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "processed" / "warehouse.duckdb"


def build_warehouse(sales_df: pd.DataFrame, customers_df: pd.DataFrame, db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    try:
        con.register("sales_df", sales_df)
        con.register("customers_df", customers_df)
        con.execute("CREATE OR REPLACE TABLE sales AS SELECT * FROM sales_df")
        con.execute("CREATE OR REPLACE TABLE customers AS SELECT * FROM customers_df")
    finally:
        con.close()


def connect(db_path: Path = DB_PATH, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(db_path), read_only=read_only)
