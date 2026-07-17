# Vaelith Business Health Scanner

> **This is a demo-repo snapshot, not the source of truth.** It's a copy
> of the real project repo with demo/lockdown mode hardcoded on, meant to
> be deployed as the public embed on the company site. See `../README.md`
> (the vaelith-demos repo root) before editing anything here — fixes made
> in this copy won't propagate back to the real repo, and will be lost the
> next time this folder gets re-synced from it.

**Engineering Clarity from Complexity.**

A pure Data Engineering + Business Intelligence product. Upload a store's raw
orders/items/payments/products/customers data and get back revenue trends,
product performance, RFM customer segmentation, and a prioritized set of
recommendations — as a report and a PDF export.

No machine learning, no predictions, no confidence scores. Every number in
this product is a deterministic function of the input data: cleaned,
joined, aggregated, and templated into plain language. That's the whole
premise — see [`docs/spec.md`](docs/spec.md) for the original brief this
was built against.

---

## Project structure

```
vaelith-health-scanner/
├── data/
│   ├── raw/sample/          # synthetic Olist-shaped fixture data (see below)
│   └── processed/           # output of the CLI pipeline run
├── src/
│   ├── etl/
│   │   ├── extract.py       # loads xlsx/csv, tolerant filename matching
│   │   ├── clean.py         # dedupe, nulls, dtype validation, the two fact grains
│   │   └── pipeline.py      # orchestrates ETL + analysis into one payload
│   ├── analysis/
│   │   ├── revenue_trends.py
│   │   ├── product_performance.py
│   │   ├── rfm_segmentation.py
│   │   ├── kpis.py
│   │   ├── executive_summary.py   # templated text generation, not an LLM
│   │   └── pdf_report.py          # reportlab PDF export
│   ├── api/
│   │   └── main.py          # FastAPI: /api/analyze, /api/report/pdf
│   └── utils/
│       └── config.py        # thresholds, column names, RFM rules — single source of truth
├── frontend/                # Next.js (App Router) + TypeScript + Tailwind + Recharts
│   ├── app/                 # single page: app/page.tsx
│   ├── components/          # Hero, RevenueTrendChart, KpiRow, ProductPerformanceTable,
│   │                         # CustomerSegments, ExecutiveSummary, ExportSection
│   └── lib/                 # types.ts (mirrors the API schema), api.ts, format.ts
├── scripts/
│   └── generate_sample_data.py   # regenerates the fixture data in data/raw/sample/
├── requirements.txt
└── README.md
```

## Why it's a single page

Per the product's own design principle (shared with the sister project,
Beacon): no multi-page dashboard sprawl. Everything lives on one scroll —
Hero → Revenue Trends → KPIs → Product Performance → Customer Segments →
Executive Summary → Export to PDF — because a store owner should get the
full picture without navigating anywhere.

---

## Running it locally

### 1. Backend (FastAPI)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# regenerate the synthetic sample dataset if you don't have real Olist exports yet
python3 scripts/generate_sample_data.py

uvicorn src.api.main:app --reload --port 8000
```

The API is now at `http://localhost:8000`. Try it without a frontend:

```bash
curl -X POST "http://localhost:8000/api/analyze?use_sample=true" | python3 -m json.tool
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.local.example .env.local   # points NEXT_PUBLIC_API_URL at the backend above
npm run dev
```

Open `http://localhost:3000`. Click **"Try it with sample data instead"**
for an instant demo, or drop in real files (see below).

### 3. Using real data

Drop your five `.xlsx` or `.csv` exports onto the upload area — filenames
don't need to match exactly, they're matched by keyword the same way the
Olist filenames are (`orders`, `order_items`, `order_payments`, `products`,
`customers`, and optionally `product_category_name_translation`). See
`src/utils/config.py` → `EXPECTED_FILES` for the exact matching rules.

### 4. Public demo mode (locked to sample data only)

For a version safe to embed on a public site (e.g. a live box on a
portfolio or company page) where visitors shouldn't be able to upload their
own business data, set **both** of these before building/running:

```bash
# backend
export DEMO_MODE=true
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# frontend
# in frontend/.env.local:
NEXT_PUBLIC_DEMO_MODE=true
```

`NEXT_PUBLIC_DEMO_MODE` only changes the UI — it removes the upload area
and file checklist, leaving a single "Run the live demo" button. That
alone isn't a real restriction, since anyone can still call the API
directly. The actual enforcement is the backend's `DEMO_MODE`: when set,
`/api/analyze` and `/api/report/pdf` return `403` on any request that
includes an uploaded file, and always serve the bundled sample dataset
regardless of what's requested. Set both together for a real public demo;
setting only the frontend flag is cosmetic and not a security boundary.

---

## Data engineering decisions worth knowing about

These are the calls that separate "joined some CSVs" from actual modeling,
and are the reason this project exists as a portfolio piece:

**1. `customer_unique_id`, not `customer_id`, for everything person-level.**
Olist mints a fresh `customer_id` per *order*, not per person. Grouping RFM
or repeat-purchase-rate on `customer_id` makes every customer look like a
first-time buyer and silently breaks the whole segmentation. Recency,
Frequency, and Monetary all roll up on `customer_unique_id` — see
`src/etl/clean.py`.

**2. Two fact grains, not one flattened join.**
`order_items` and `order_payments` are both multi-row-per-order (multiple
line items; multiple payment installments or split methods). Joining them
directly fans out and inflates revenue. Instead there are two grains built
off the same delivered-only order filter:
  - **order-grain** (`order_fact`): orders → payments, pre-aggregated by
    `order_id` — used for revenue trends, AOV, RFM Monetary.
  - **item-grain** (`item_fact`): orders → order_items → products — used
    for product/category performance.

**3. Partial-month guard on the growth-rate headline.**
If the most recent calendar month in the data isn't over yet (data cut off
mid-month), its revenue will look like a sharp decline purely because the
month is incomplete — not because the business slowed down. The dashboard
still charts that partial month (dimmed, labeled), but the growth-rate
figure quoted in the KPI row and executive summary is calculated off the
last *complete* month instead. See `summarize_trend()` in
`src/analysis/revenue_trends.py`.

**4. RFM is explicitly rule-based, not a model.**
Recency/Frequency/Monetary are quintile-bucketed (1–5) directly from the
data in each run, and segment labels come from fixed, human-authored
thresholds on the summed score. There's no fitting, no training set, no
probability estimate. This distinction is called out in the UI, the PDF,
and the code comments — see `src/analysis/rfm_segmentation.py`.

**5. Every cleaning step is logged, not silent.**
Duplicate rows removed, missing categories filled, orders dropped for
missing payment records — all of it surfaces as plain-language notes in
the API response (`meta.data_notes`) and is collapsible in the UI. A
report that hides its own data quality issues isn't trustworthy BI.

---

## Sample / fixture data

`data/raw/sample/` contains a small synthetic dataset (~500 orders, ~90
products, ~260 customers) generated by `scripts/generate_sample_data.py`,
matching the exact Olist schema. It deliberately includes realistic mess —
duplicate rows, a few missing categories, a few missing delivery dates —
so the ETL's cleaning logic has something real to do. This is fixture data
only; swap in the real Olist exports (or a real store's data) for an
actual client-facing report.

## Tech stack

- **Frontend:** Next.js, TypeScript, Tailwind CSS, Recharts
- **Backend:** FastAPI, Pandas, NumPy (no scikit-learn — this is analysis, not prediction)
- **PDF export:** ReportLab (pure Python, no headless-browser dependency)
- **Data:** Olist e-commerce dataset (same source as Vaelith Beacon)

## Relationship to the rest of the portfolio

| Product | Focus | 
|---|---|
| Vaelith Beacon | Data Engineering + Machine Learning |
| **Business Health Scanner** | **Data Engineering only** |
| Customer Churn Predictor | Machine Learning only |

Same visual identity, same underlying philosophy (sell the decision, not
the technology) — each proves a distinct capability on its own.
