import pandas as pd
import pytest

from analytics.churn import compute_churn
from analytics.dre import compute_dre
from analytics.metas import compute_metas
from analytics.produtos import compute_produtos
from api.filters import filter_customers, filter_sales


@pytest.fixture
def sales_df():
    return pd.DataFrame(
        [
            {
                "date": pd.Timestamp("2023-01-05"),
                "month": "2023-01",
                "sales": 100.0,
                "profit": 20.0,
                "qty": 2,
                "category": "Furniture",
                "subcategory": "Chairs",
                "region": "South",
                "segment": "Consumer",
                "product": "Chair A",
                "discount": 0.0,
            },
            {
                "date": pd.Timestamp("2023-02-10"),
                "month": "2023-02",
                "sales": 200.0,
                "profit": 50.0,
                "qty": 4,
                "category": "Furniture",
                "subcategory": "Tables",
                "region": "West",
                "segment": "Corporate",
                "product": "Table B",
                "discount": 0.1,
            },
            {
                "date": pd.Timestamp("2023-02-20"),
                "month": "2023-02",
                "sales": 50.0,
                "profit": -10.0,
                "qty": 1,
                "category": "Office Supplies",
                "subcategory": "Paper",
                "region": "South",
                "segment": "Consumer",
                "product": "Paper C",
                "discount": 0.2,
            },
        ]
    )


@pytest.fixture
def customers_df():
    return pd.DataFrame(
        [
            {
                "contract": "Month-to-month",
                "internet": "Fiber optic",
                "tenure": 2,
                "monthly": 80.0,
                "churn": True,
            },
            {
                "contract": "Month-to-month",
                "internet": "DSL",
                "tenure": 30,
                "monthly": 50.0,
                "churn": False,
            },
            {
                "contract": "Two year",
                "internet": "Fiber optic",
                "tenure": 60,
                "monthly": 90.0,
                "churn": False,
            },
        ]
    )


# --- DRE ---


def test_compute_dre_kpis(sales_df):
    result = compute_dre(sales_df)
    kpis = result["kpis"]
    assert kpis["receita"] == pytest.approx(350.0)
    assert kpis["lucro"] == pytest.approx(60.0)
    assert kpis["custo"] == pytest.approx(290.0)
    assert kpis["margem"] == pytest.approx(60.0 / 350.0)


def test_compute_dre_trend_sorted_by_month(sales_df):
    result = compute_dre(sales_df)
    assert result["trend"]["months"] == ["2023-01", "2023-02"]
    assert result["trend"]["sales"] == pytest.approx([100.0, 250.0])


def test_compute_dre_by_category_sorted_by_receita_desc(sales_df):
    result = compute_dre(sales_df)
    cats = [row["category"] for row in result["by_category"]]
    assert cats[0] == "Furniture"  # 300 > 50


def test_compute_dre_handles_empty_dataframe():
    empty = pd.DataFrame(columns=["date", "month", "sales", "profit", "category"])
    result = compute_dre(empty)
    assert result["kpis"]["receita"] == 0.0
    assert result["kpis"]["margem"] == 0.0


# --- Metas ---


def test_compute_metas_first_month_has_no_meta(sales_df):
    result = compute_metas(sales_df, growth_pct=10.0)
    assert result["meta"][0] is None
    assert result["table"][0]["status"] is None


def test_compute_metas_second_month_grows_from_first(sales_df):
    result = compute_metas(sales_df, growth_pct=10.0)
    # month 1 real = 100, growth 10% -> meta for month 2 = 110
    assert result["meta"][1] == pytest.approx(110.0)


def test_compute_metas_status_above_when_real_meets_goal(sales_df):
    result = compute_metas(sales_df, growth_pct=10.0)
    # month 2 real = 250 >= meta 110 -> "acima"
    assert result["table"][1]["status"] == "acima"
    assert result["kpis"]["meses_acima"] == 1


def test_compute_metas_status_below_when_real_misses_goal(sales_df):
    result = compute_metas(sales_df, growth_pct=200.0)
    # month 1 real=100, growth 200% -> meta = 300; month 2 real = 250 < 300
    assert result["table"][1]["status"] == "abaixo"
    assert result["kpis"]["meses_acima"] == 0


# --- Produtos ---


def test_compute_produtos_kpis(sales_df):
    result = compute_produtos(sales_df)
    assert result["kpis"]["receita_total"] == pytest.approx(350.0)
    assert result["kpis"]["produto_top"] == "Table B"  # highest single-product receita


def test_compute_produtos_pareto_reaches_100_percent(sales_df):
    result = compute_produtos(sales_df)
    assert result["pareto"][-1] == pytest.approx(1.0)


def test_compute_produtos_treemap_groups_by_category(sales_df):
    result = compute_produtos(sales_df)
    names = {node["name"] for node in result["treemap"]}
    assert names == {"Furniture", "Office Supplies"}


def test_compute_produtos_ranking_capped_at_15(sales_df):
    result = compute_produtos(sales_df)
    assert len(result["ranking"]) <= 15
    assert result["ranking"][0]["rank"] == 1


# --- Churn ---


def test_compute_churn_kpis(customers_df):
    result = compute_churn(customers_df)
    assert result["kpis"]["taxa_geral"] == pytest.approx(1 / 3)
    assert result["kpis"]["ativos"] == 2
    assert result["kpis"]["cancelados"] == 1
    assert result["kpis"]["receita_risco"] == pytest.approx(80.0)


def test_compute_churn_by_class_sorted_by_taxa_desc(customers_df):
    result = compute_churn(customers_df)
    taxas = [row["taxa"] for row in result["by_class"]]
    assert taxas == sorted(taxas, reverse=True)


def test_compute_churn_tenure_buckets(customers_df):
    result = compute_churn(customers_df)
    labels = [b["label"] for b in result["tenure"]]
    assert labels == ["0-6m", "6-12m", "12-24m", "24-48m", "48m+"]
    bucket_0_6 = next(b for b in result["tenure"] if b["label"] == "0-6m")
    assert bucket_0_6["total"] == 1
    assert bucket_0_6["taxa"] == pytest.approx(1.0)


# --- Filters ---


def test_filter_sales_by_region(sales_df):
    out = filter_sales(sales_df, region="South")
    assert set(out["region"]) == {"South"}
    assert len(out) == 2


def test_filter_sales_todas_is_noop(sales_df):
    out = filter_sales(sales_df, region="Todas")
    assert len(out) == len(sales_df)


def test_filter_sales_by_month_range(sales_df):
    out = filter_sales(sales_df, start="2023-02", end="2023-02")
    assert set(out["month"]) == {"2023-02"}


def test_filter_customers_by_contract(customers_df):
    out = filter_customers(customers_df, contract="Month-to-month")
    assert len(out) == 2
    assert set(out["contract"]) == {"Month-to-month"}
