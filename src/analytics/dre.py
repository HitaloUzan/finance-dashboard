"""DRE (simplified income statement) — ported from the prototype's renderDre().

See docs/decisions.md ADR-003: SuperStore only has Sales/Profit/Discount, no
real COGS/opex split, so "Custos & Despesas" is the implicit Sales − Profit
gap, not a real accounting line item.
"""

import pandas as pd


def compute_dre(df: pd.DataFrame) -> dict:
    receita = float(df["sales"].sum())
    lucro = float(df["profit"].sum())
    custo = receita - lucro
    margem = lucro / receita if receita else 0.0

    by_month = df.groupby("month")[["sales", "profit"]].sum().reset_index().sort_values("month")

    by_category = df.groupby("category")[["sales", "profit"]].sum().reset_index()
    by_category = by_category.rename(columns={"sales": "receita", "profit": "lucro"})
    by_category["custo"] = by_category["receita"] - by_category["lucro"]
    by_category["margem"] = by_category.apply(
        lambda r: r["lucro"] / r["receita"] if r["receita"] else 0.0, axis=1
    )
    by_category = by_category.sort_values("receita", ascending=False)

    return {
        "kpis": {"receita": receita, "custo": custo, "lucro": lucro, "margem": margem},
        "trend": {
            "months": by_month["month"].tolist(),
            "sales": by_month["sales"].astype(float).tolist(),
            "profit": by_month["profit"].astype(float).tolist(),
        },
        "by_category": [
            {
                "category": row["category"],
                "receita": float(row["receita"]),
                "custo": float(row["custo"]),
                "lucro": float(row["lucro"]),
                "margem": float(row["margem"]),
            }
            for _, row in by_category.iterrows()
        ],
    }
