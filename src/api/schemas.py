"""Pydantic response schemas. Nested chart-data payloads stay as plain
`dict`/`list` — typing every ECharts series shape would be pure overhead for
a BI JSON API where the frontend already owns the chart-option contract;
the top-level shape (kpis + the rest) is what's worth validating.
"""

from pydantic import BaseModel


class DreResponse(BaseModel):
    kpis: dict
    trend: dict
    by_category: list[dict]


class MetasResponse(BaseModel):
    kpis: dict
    growth_pct: float
    months: list[str]
    real: list[float]
    meta: list[float | None]
    table: list[dict]


class ProdutosResponse(BaseModel):
    kpis: dict
    top10: dict
    treemap: list[dict]
    pareto: list[float]
    ranking: list[dict]


class ChurnResponse(BaseModel):
    kpis: dict
    by_class: list[dict]
    tenure: list[dict]


class SalesFiltersResponse(BaseModel):
    months: list[str]
    regions: list[str]
    categories: list[str]
    segments: list[str]


class CustomerFiltersResponse(BaseModel):
    contracts: list[str]
    internets: list[str]


class HealthResponse(BaseModel):
    status: str
    sales_rows: int
    customers_rows: int
