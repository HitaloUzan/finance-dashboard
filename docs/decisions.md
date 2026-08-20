# Architecture Decision Records

## ADR-001: Automatic ETL on startup, not manual CSV upload

The starting point for this project was an existing prototype
(`dashboard-orla-varejo.html`) that let a user drag-and-drop CSVs into the browser and
parsed them client-side with PapaParse — a fine demo trick, but not how a real BI
service works, and not something a portfolio should present as the finished
architecture. This project inverts that: the two Kaggle datasets ship in `data/raw/`,
and `src/api/main.py`'s `lifespan` handler runs the full ETL (`clean_sales` +
`clean_customers` → `build_warehouse`) once at process startup, before the API accepts
any request. The frontend has no upload UI at all — it just calls `/health` on load and
shows row counts. This is the same shape a real internal dashboard would have: data
lands in a warehouse on a schedule or on deploy, and the app serves from what's already
there.

## ADR-002: DuckDB as the persistence layer; pandas (not DuckDB) for request-time filtering

Same role as [Project 3 (retail-forecast)](https://github.com/HitaloUzan/retail-forecast)'s
ADR-001: DuckDB stands in for BigQuery — a columnar, SQL-first engine with zero cloud
setup, used the same way a real warehouse would be (`src/db/warehouse.py` loads both
cleaned DataFrames into `sales`/`customers` tables via `CREATE OR REPLACE TABLE ... AS
SELECT`). But request-time filtering (`src/api/filters.py`) does **not** re-query
DuckDB per request — the two tables are loaded into memory as DataFrames once at
startup and filtered with plain pandas boolean masks. At 9,994 + 7,043 rows, a DuckDB
round-trip per request adds process/IPC overhead with no benefit over an in-memory
boolean mask — the measured p50 latencies in the README (2–9ms across all four
endpoints) reflect that choice. DuckDB still does the one job that actually matters at
this scale: durable, queryable storage built once from the raw CSVs, decoupled from
however many times the API process restarts.

## ADR-003: DRE's "Custos & Despesas" is an implicit gap, not a real accounting line

SuperStore has `Sales`, `Profit`, and `Discount` — no COGS, no opex, no tax line, no
real income-statement breakdown. `src/analytics/dre.py` computes `custo` as `receita -
lucro`, labeled in the frontend as an implicit cost/expense gap, not presented as a
real accounting "Custo dos Produtos Vendidos" line the dataset doesn't actually
support. This mirrors the roadmap's explicit instruction not to invent accounting
lines a dataset can't sustain — the DRE here is a simplified, three-line view (revenue,
inferred cost, profit) with margin, not a GAAP-style statement.

## ADR-004: Metas are entirely user-defined, not derived from the dataset

Neither Kaggle dataset carries any goal/target/quota field. `src/analytics/metas.py`
defines "meta" purely as a policy the user sets in the UI (`growthInput`, defaulted to
8% month-over-month): month N's goal = month N-1's actual revenue × (1 +
growth_pct/100). The first month in any filtered range has no goal (there's no prior
month to grow from — `table[0].meta` is `null`, not `0`, to keep "no goal defined" from
looking like "goal was zero and beaten"). This is presented as a what-if planning tool,
not a claim that the business had a real target that was hit or missed.

## ADR-005: Churn's "classe" is the Telco `Contract` column

"Churn por Classe" needed a customer segment/tier to group by, and the Telco Customer
Churn dataset's closest fit is `Contract` (Month-to-month / One year / Two year) — a
real, meaningful business dimension (it's well known in this dataset that
month-to-month customers churn far more) rather than an invented category.
`src/analytics/churn.py` groups by `contract` for the by-class breakdown and separately
buckets by `tenure` (0-6m / 6-12m / 12-24m / 24-48m / 48m+) for the retention-curve
view — two different, both real, cuts of the same table.

## ADR-006: Reused the prototype's CSS and page structure verbatim; rewrote all data logic

`static/style.css` is the prototype's design system unchanged — dark theme, IBM Plex /
Space Grotesk fonts, the four-page sidebar layout. What changed is everything that
touched data: `static/app.js` was rewritten so every page (`renderDre`, `renderMetas`,
`renderProdutos`, `renderChurn`) is `async` and calls the FastAPI backend
(`/dre`, `/metas`, `/produtos`, `/churn`) instead of parsing an uploaded CSV
client-side, and the upload UI in `static/index.html` was replaced with a static
"Fonte de dados" panel populated from `/health`. Keeping the design system fixed and
changing only the data path made it possible to verify the port was behaviorally
correct (same charts, same tables, same filters) rather than a from-scratch rebuild.

## ADR-007: Python 3.14 as the dev environment

Same situation as the other four projects in this portfolio: only Python 3.14.4 is
installed here, and every dependency (fastapi, duckdb, pandas, pydantic, uvicorn)
resolved prebuilt `cp314` wheels with no compilation issues. `Dockerfile` uses the
matching `python:3.14-slim` base image.

## ADR-008: DuckDB's warehouse file is rebuilt fresh on every container start, not committed

Unlike [Project 4 (churn-mlops)](https://github.com/HitaloUzan/churn-mlops)'s
MLflow registry (ADR-007 there), DuckDB's on-disk file does **not** bake an absolute
host path into itself — the same `warehouse.duckdb` file opens correctly regardless of
which machine or container it's opened from. So there was no equivalent portability
trap to design around here. Even so, `data/processed/` (and `*.duckdb` generally) stays
gitignored and un-committed: the ETL that builds it runs automatically at every
process startup (ADR-001) in ~0.6s end-to-end (measured, see README), so committing a
pre-built copy would only add a stale binary file to the repo for no benefit.
