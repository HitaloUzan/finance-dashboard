"""Finance dashboard API. ETL runs automatically at startup (no manual CSV
upload — see docs/decisions.md ADR-001): builds the DuckDB warehouse from
the raw CSVs, then loads both tables into memory for request-time filtering.
"""

import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.staticfiles import StaticFiles

from analytics.churn import compute_churn
from analytics.dre import compute_dre
from analytics.metas import compute_metas
from analytics.produtos import compute_produtos
from api.filters import filter_customers, filter_sales
from api.schemas import (
    ChurnResponse,
    CustomerFiltersResponse,
    DreResponse,
    HealthResponse,
    MetasResponse,
    ProdutosResponse,
    SalesFiltersResponse,
)
from db.warehouse import build_warehouse, connect
from pipeline.clean import clean_customers, clean_sales
from pipeline.ingest import load_customers_raw, load_sales_raw

ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "static"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("finance-dashboard-api")

state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Running ETL: SuperStore + Telco -> DuckDB...")
    sales = clean_sales(load_sales_raw())
    customers = clean_customers(load_customers_raw())
    build_warehouse(sales, customers)

    con = connect()
    try:
        state["sales"] = con.execute("SELECT * FROM sales").df()
        state["customers"] = con.execute("SELECT * FROM customers").df()
    finally:
        con.close()

    logger.info(f"Loaded {len(state['sales'])} sales rows, {len(state['customers'])} customer rows")
    yield
    state.clear()


app = FastAPI(
    title="Finance Dashboard API",
    description="DRE, Metas, Produtos, and Churn por Classe — SuperStore + Telco Customer Churn.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        json.dumps(
            {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        )
    )
    response.headers["X-Process-Time-Ms"] = str(duration_ms)
    return response


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        sales_rows=len(state.get("sales", [])),
        customers_rows=len(state.get("customers", [])),
    )


@app.get("/filters/sales", response_model=SalesFiltersResponse)
def sales_filters():
    df = state["sales"]
    return SalesFiltersResponse(
        months=sorted(df["month"].unique().tolist()),
        regions=sorted(df["region"].unique().tolist()),
        categories=sorted(df["category"].unique().tolist()),
        segments=sorted(df["segment"].unique().tolist()),
    )


@app.get("/filters/customers", response_model=CustomerFiltersResponse)
def customer_filters():
    df = state["customers"]
    return CustomerFiltersResponse(
        contracts=sorted(df["contract"].unique().tolist()),
        internets=sorted(df["internet"].unique().tolist()),
    )


@app.get("/dre", response_model=DreResponse)
def dre(
    start: str | None = None,
    end: str | None = None,
    region: str | None = None,
    category: str | None = None,
    segment: str | None = None,
):
    filtered = filter_sales(state["sales"], start, end, region, category, segment)
    return DreResponse(**compute_dre(filtered))


@app.get("/metas", response_model=MetasResponse)
def metas(
    start: str | None = None,
    end: str | None = None,
    region: str | None = None,
    category: str | None = None,
    segment: str | None = None,
    growth_pct: float = Query(8.0, description="Monthly growth target, as a percentage"),
):
    filtered = filter_sales(state["sales"], start, end, region, category, segment)
    return MetasResponse(**compute_metas(filtered, growth_pct))


@app.get("/produtos", response_model=ProdutosResponse)
def produtos(
    start: str | None = None,
    end: str | None = None,
    region: str | None = None,
    category: str | None = None,
    segment: str | None = None,
):
    filtered = filter_sales(state["sales"], start, end, region, category, segment)
    return ProdutosResponse(**compute_produtos(filtered))


@app.get("/churn", response_model=ChurnResponse)
def churn(contract: str | None = None, internet: str | None = None):
    filtered = filter_customers(state["customers"], contract, internet)
    return ChurnResponse(**compute_churn(filtered))


if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
