"""Metas (goals) — ported from the prototype's renderMetas().

See docs/decisions.md ADR-004: the Kaggle dataset carries no target/goal
data. The "meta" is entirely user-defined: month N's goal = month N-1's
actual revenue x (1 + growth_pct/100). The first month in range has no goal
(nothing to grow from).
"""

import pandas as pd


def compute_metas(df: pd.DataFrame, growth_pct: float) -> dict:
    by_month = df.groupby("month")["sales"].sum().reset_index().sort_values("month")
    months = by_month["month"].tolist()
    reais = by_month["sales"].astype(float).tolist()

    metas: list[float | None] = [None]
    acum_real, acum_meta, acima, com_meta = 0.0, 0.0, 0, 0

    for i in range(1, len(months)):
        meta = reais[i - 1] * (1 + growth_pct / 100)
        metas.append(meta)
        acum_real += reais[i]
        acum_meta += meta
        com_meta += 1
        if reais[i] >= meta:
            acima += 1

    atingimento = acum_real / acum_meta if acum_meta else 0.0

    table = []
    for i, month in enumerate(months):
        if i == 0:
            table.append(
                {"month": month, "real": reais[i], "meta": None, "atingimento": None, "status": None}
            )
        else:
            meta = metas[i]
            at = reais[i] / meta if meta else 0.0
            table.append(
                {
                    "month": month,
                    "real": reais[i],
                    "meta": meta,
                    "atingimento": at,
                    "status": "acima" if at >= 1 else "abaixo",
                }
            )

    return {
        "kpis": {
            "receita_periodo": acum_real,
            "meta_acumulada": acum_meta,
            "atingimento": atingimento,
            "meses_acima": acima,
            "meses_com_meta": com_meta,
        },
        "growth_pct": growth_pct,
        "months": months,
        "real": reais,
        "meta": metas,
        "table": table,
    }
