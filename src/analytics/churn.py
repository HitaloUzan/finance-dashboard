"""Churn por Classe — ported from the prototype's renderChurn().

See docs/decisions.md ADR-005: "classe" = the Telco `Contract` column
(Month-to-month / One year / Two year) — the closest thing this dataset has
to a customer segment/tier.
"""

import pandas as pd

TENURE_BUCKETS = [
    (0, 6, "0-6m"),
    (6, 12, "6-12m"),
    (12, 24, "12-24m"),
    (24, 48, "24-48m"),
    (48, float("inf"), "48m+"),
]


def compute_churn(df: pd.DataFrame) -> dict:
    total = len(df)
    churned = int(df["churn"].sum())
    taxa = churned / total if total else 0.0
    receita_risco = float(df.loc[df["churn"], "monthly"].sum())

    by_class = []
    for contract, group in df.groupby("contract"):
        g_total = len(group)
        g_churned = int(group["churn"].sum())
        by_class.append(
            {
                "contract": contract,
                "total": g_total,
                "churned": g_churned,
                "taxa": g_churned / g_total if g_total else 0.0,
                "receita_risco": float(group.loc[group["churn"], "monthly"].sum()),
            }
        )
    by_class.sort(key=lambda r: r["taxa"], reverse=True)

    tenure = []
    for lo, hi, label in TENURE_BUCKETS:
        bucket = df[(df["tenure"] >= lo) & (df["tenure"] < hi)]
        b_total = len(bucket)
        tenure.append(
            {
                "label": label,
                "taxa": float(bucket["churn"].mean()) if b_total else 0.0,
                "total": b_total,
            }
        )

    return {
        "kpis": {
            "taxa_geral": taxa,
            "ativos": total - churned,
            "cancelados": churned,
            "receita_risco": receita_risco,
        },
        "by_class": by_class,
        "tenure": tenure,
    }
