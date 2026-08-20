import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["sales_rows"] == 9994
    assert body["customers_rows"] == 7043


def test_filters_sales(client):
    response = client.get("/filters/sales")
    assert response.status_code == 200
    body = response.json()
    assert "South" in body["regions"]
    assert len(body["months"]) > 0


def test_filters_customers(client):
    response = client.get("/filters/customers")
    assert response.status_code == 200
    body = response.json()
    assert "Month-to-month" in body["contracts"]


def test_dre_unfiltered(client):
    response = client.get("/dre")
    assert response.status_code == 200
    body = response.json()
    assert body["kpis"]["receita"] > 0
    assert len(body["trend"]["months"]) > 0
    assert len(body["by_category"]) > 0


def test_dre_filtered_by_region_returns_subset(client):
    full = client.get("/dre").json()
    filtered = client.get("/dre", params={"region": "South"}).json()
    assert filtered["kpis"]["receita"] < full["kpis"]["receita"]


def test_metas_default_growth(client):
    response = client.get("/metas")
    assert response.status_code == 200
    body = response.json()
    assert body["growth_pct"] == 8.0
    assert body["meta"][0] is None


def test_metas_custom_growth(client):
    response = client.get("/metas", params={"growth_pct": 15})
    assert response.status_code == 200
    assert response.json()["growth_pct"] == 15.0


def test_produtos_unfiltered(client):
    response = client.get("/produtos")
    assert response.status_code == 200
    body = response.json()
    assert body["kpis"]["receita_total"] > 0
    assert len(body["ranking"]) > 0
    assert len(body["top10"]["products"]) == 10


def test_churn_unfiltered(client):
    response = client.get("/churn")
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["kpis"]["taxa_geral"] <= 1
    assert len(body["by_class"]) == 3  # Month-to-month, One year, Two year
    assert len(body["tenure"]) == 5


def test_churn_filtered_by_contract_changes_rate(client):
    full = client.get("/churn").json()
    filtered = client.get("/churn", params={"contract": "Month-to-month"}).json()
    assert filtered["kpis"]["taxa_geral"] != full["kpis"]["taxa_geral"]


def test_static_index_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
