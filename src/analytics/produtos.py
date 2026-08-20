"""Produtos (bestsellers) — ported from the prototype's renderProdutos()."""

import pandas as pd


def compute_produtos(df: pd.DataFrame) -> dict:
    by_prod = (
        df.groupby(["product", "category"])[["sales", "profit", "qty"]]
        .sum()
        .reset_index()
        .rename(columns={"sales": "receita", "profit": "lucro"})
        .sort_values("receita", ascending=False)
    )

    receita_total = float(by_prod["receita"].sum())
    qty_total = float(by_prod["qty"].sum())
    margem_media = float(by_prod["lucro"].sum()) / receita_total if receita_total else 0.0

    top10 = by_prod.head(10)

    by_cat_sub = df.groupby(["category", "subcategory"])["sales"].sum().reset_index()
    treemap = [
        {
            "name": category,
            "children": [
                {"name": row["subcategory"], "value": round(float(row["sales"]))}
                for _, row in group.iterrows()
            ],
        }
        for category, group in by_cat_sub.groupby("category")
    ]

    cum_share = (by_prod["receita"].cumsum() / receita_total).astype(float).tolist() if receita_total else []

    ranking = by_prod.head(15).copy()
    ranking["margem"] = ranking.apply(lambda r: r["lucro"] / r["receita"] if r["receita"] else 0.0, axis=1)

    return {
        "kpis": {
            "receita_total": receita_total,
            "produto_top": by_prod.iloc[0]["product"] if len(by_prod) else None,
            "ticket_medio": receita_total / qty_total if qty_total else 0.0,
            "margem_media": margem_media,
        },
        "top10": {
            "products": top10["product"].tolist(),
            "receita": top10["receita"].astype(float).tolist(),
        },
        "treemap": treemap,
        "pareto": cum_share,
        "ranking": [
            {
                "rank": i + 1,
                "product": row["product"],
                "category": row["category"],
                "receita": float(row["receita"]),
                "qty": float(row["qty"]),
                "margem": float(row["margem"]),
            }
            for i, (_, row) in enumerate(ranking.iterrows())
        ],
    }
