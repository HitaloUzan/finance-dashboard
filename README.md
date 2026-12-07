# Finance Dashboard — DRE, Metas, Produtos e Churn por Classe

A BI dashboard that evolves a static, browser-only prototype (drag-and-drop CSV,
client-side parsing) into a real service: a FastAPI backend with an automatic ETL
pipeline into DuckDB, and the exact same frontend design consuming a JSON API instead
of an uploaded file. Part of a 5-project portfolio; see
[Project 1 (churn-pipeline)](https://github.com/HitaloUzan/churn-pipeline),
[Project 2 (ticket-triage)](https://github.com/HitaloUzan/ticket-triage),
[Project 3 (retail-forecast)](https://github.com/HitaloUzan/retail-forecast), and
[Project 4 (churn-mlops)](https://github.com/HitaloUzan/churn-mlops) for the rest.

| DRE | Churn por Classe |
|---|---|
| ![DRE page](docs/figures/dashboard_dre.png) | ![Churn page](docs/figures/dashboard_churn.png) |

## 1. Business problem

A retail operations team needs four different views into the same underlying data
without hand-building a spreadsheet each time: a simplified income statement (DRE),
progress against a self-defined revenue growth target (Metas), a bestseller/Pareto
breakdown by product (Produtos), and a churn breakdown by customer contract type
(Churn por Classe). This project builds all four as a single dashboard backed by two
public Kaggle datasets — Superstore (retail sales/profit) and Telco Customer Churn —
joined only at the UI level (they don't share a key; each dataset drives two of the
four pages).

## 2. Architecture

```mermaid
flowchart LR
    A[Superstore CSV\n9,994 rows] --> C[ETL: clean_sales]
    B[Telco Churn CSV\n7,043 rows] --> D[ETL: clean_customers]
    C --> E[DuckDB warehouse\nsales / customers tables]
    D --> E
    E -->|loaded once at startup| F[In-memory DataFrames\npandas filtering per request]
    F --> G[FastAPI\n/dre /metas /produtos /churn]
    G --> H[Static SPA\nvanilla JS + ECharts]
    G --> I[Docker]
    I --> J[Cloud Run\nmanifest ready, not yet deployed]
```

ETL runs automatically in the FastAPI `lifespan` handler on every process start — no
upload button, no manual step (ADR-001). See `docs/decisions.md` for the full set of
architecture decisions.

## 3. Stack and why

| Tool | Why |
|---|---|
| **DuckDB** | Stands in for BigQuery (ADR-002), same role as Project 3 — persists the two cleaned tables, built once at startup from the raw CSVs. |
| **pandas** | Request-time filtering happens in memory, not via DuckDB round-trips (ADR-002) — at this row count, boolean masking is faster and simpler. |
| **FastAPI + Pydantic** | Four analytics endpoints plus `/health` and `/filters/*`, typed responses, automatic OpenAPI docs. |
| **Vanilla JS + ECharts** | The prototype's exact design system (`static/style.css`), rewired to call the API instead of parsing an uploaded file (ADR-006). |
| **Docker (multi-stage)** | Same pattern as Projects 1–4 — CI/deploy packaging, not something that needs to run locally day to day. |
| **GitHub Actions** | Lint → test → Docker build on every push. |

## 4. Results

**Real numbers, unfiltered, straight from the running API:**

- **DRE**: receita R$ 2.297.200,86 · lucro R$ 286.397,02 · margem 12,47% across 9,994
  Superstore rows.
- **Metas** (default 8% month-over-month growth target): 95,5% atingimento acumulado
  across the 47 months that have a defined goal — 21 of those 47 months beat their
  target.
- **Produtos**: top single product is the *Canon imageCLASS 2200 Advanced Copier*;
  ticket médio R$ 60,66.
- **Churn**: 26,5% overall churn rate across 7,043 customers (5,174 active / 1,869
  cancelled), R$ 139.130,85/month in at-risk revenue. Breaking down by `Contract`
  (ADR-005) shows why the aggregate number alone is misleading: **Month-to-month
  churns at 42,7%** (1,655 of 3,875), **One year at 11,3%**, **Two year at only 2,8%**
  — a >15x spread hidden inside the blended rate.

**ETL performance**: full pipeline (load both CSVs → clean → build DuckDB warehouse →
load into memory) runs in **~570ms** at process startup, measured end-to-end.

**API latency**, 50 sequential requests after warmup, unfiltered:

| Endpoint | p50 | p95 |
|---|---|---|
| `/dre` | 4.60ms | 6.12ms |
| `/metas` | 2.38ms | 2.78ms |
| `/produtos` | 9.09ms | 10.05ms |
| `/churn` | 4.25ms | 5.25ms |

## 5. How to run locally

```bash
# 1. Setup
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash
pip install -r requirements-dev.txt

# 2. Run the API (ETL runs automatically on startup — no separate step)
uvicorn api.main:app --app-dir src --reload
# → http://127.0.0.1:8000/ for the dashboard
# → http://127.0.0.1:8000/docs for interactive Swagger UI

# 3. Tests + lint
pytest tests/ -v
ruff check src/ tests/
```

**Run with Docker instead:**

```bash
docker build -t finance-dashboard-api .
docker run -p 8080:8080 finance-dashboard-api
curl http://localhost:8080/health
# {"status":"ok","sales_rows":9994,"customers_rows":7043}
```

Example flow:

```bash
curl "http://localhost:8080/dre?region=South"
curl "http://localhost:8080/metas?growth_pct=15"
curl "http://localhost:8080/churn?contract=Month-to-month"
```

## 6. Live deploy

Not deployed yet. The repo is ready for a one-click deploy on [Render](https://render.com)
using `render.yaml` (Docker runtime, free
plan, `/health` as the health-check path) — connect the GitHub repo on Render as a
Blueprint and it builds straight from the existing `Dockerfile`, no extra config.
`deploy/cloudrun.yaml` is also kept as a Cloud Run alternative, not currently used.

## 7. Limitations and next steps

- **DRE is a simplified three-line view, not a real accounting statement** (ADR-003):
  Superstore has no COGS/opex breakdown, so "custo" is `receita - lucro`, presented
  as an implicit gap, not a claim the dataset can't support.
- **Metas are entirely user-defined** (ADR-004): neither dataset carries goal/target
  data — the growth percentage is a what-if planning input, not a historical target
  that was actually set.
- **Sales and customer data aren't joined** (no shared key between Superstore and
  Telco): DRE/Metas/Produtos and Churn por Classe are four views over two independent
  datasets, not a unified customer-to-revenue picture. A real deployment would need a
  shared customer/order key to connect them.
- **DuckDB stands in for BigQuery** (ADR-002): the warehouse-build SQL would run
  unchanged against BigQuery if this were deployed against a real GCP data warehouse.
- **Next step**: deploy to Cloud Run using `deploy/cloudrun.yaml` and link the live
  endpoint here.
