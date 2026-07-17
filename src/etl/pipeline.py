"""
Pipeline orchestrator.

run_pipeline() is the single entry point used by both the FastAPI layer
and any offline/CLI usage. It returns one JSON-serializable dict shaped
exactly like the frontend's expected API response (see frontend/lib/types.ts),
so the API layer is a thin wrapper around this, not a second source of truth.
"""
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Union

import pandas as pd

from src.analysis import executive_summary, kpis as kpi_mod, product_performance, revenue_trends, rfm_segmentation
from src.etl import clean, extract
from src.utils.config import PROCESSED_DIR, SAMPLE_DIR


def _load_tables(source: Union[str, Path, Dict[str, "IO"], None]) -> Dict[str, pd.DataFrame]:
    if source is None:
        source = SAMPLE_DIR
    if isinstance(source, dict):
        return extract.load_from_uploads(source)
    return extract.load_from_directory(source)


def run_pipeline(source: Union[str, Path, Dict[str, "IO"], None] = None,
                  source_label: str = "Sample dataset") -> dict:
    tables = _load_tables(source)
    cleaned = clean.clean_and_model(tables)

    order_fact, item_fact = cleaned.order_fact, cleaned.item_fact

    monthly = revenue_trends.monthly_revenue(order_fact)
    weekly = revenue_trends.weekly_revenue(order_fact)
    trend_summary = revenue_trends.summarize_trend(monthly, max_order_date=order_fact["order_date"].max())

    kpis = kpi_mod.compute_kpis(order_fact, item_fact)
    top_bottom = product_performance.top_bottom_products(item_fact)
    categories = product_performance.category_breakdown(item_fact)
    trending = product_performance.trending_products(item_fact)
    velocity = product_performance.sales_velocity(item_fact)

    rfm_df = rfm_segmentation.compute_rfm(order_fact)
    segments = rfm_segmentation.segment_summary(rfm_df)

    summary_text = executive_summary.build_executive_summary(
        trend_summary, kpis, segments, trending, cleaned.warnings
    )
    recommendations = executive_summary.build_recommendations(
        trend_summary, kpis, segments, trending, velocity, top_bottom
    )

    period_start = order_fact["order_date"].min()
    period_end = order_fact["order_date"].max()

    payload = {
        "meta": {
            "source_label": source_label,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period_start": period_start.strftime("%Y-%m-%d") if pd.notna(period_start) else None,
            "period_end": period_end.strftime("%Y-%m-%d") if pd.notna(period_end) else None,
            "total_orders_analyzed": int(order_fact["order_id"].nunique()),
            "total_customers_analyzed": int(order_fact["customer_unique_id"].nunique()),
            "data_notes": cleaned.warnings,
        },
        "revenue_trend": {
            "monthly": [
                {
                    "period": r.period.strftime("%Y-%m"),
                    "revenue": round(float(r.revenue), 2),
                    "orders": int(r.orders),
                    "growth_rate": round(float(r.growth_rate), 4) if pd.notna(r.growth_rate) else None,
                    "is_partial": bool(
                        trend_summary.get("partial_period_label") == r.period.strftime("%Y-%m")
                    ),
                }
                for r in monthly.itertuples()
            ],
            "weekly": [
                {
                    "period": r.period.strftime("%Y-%m-%d"),
                    "revenue": round(float(r.revenue), 2),
                    "orders": int(r.orders),
                    "growth_rate": round(float(r.growth_rate), 4) if pd.notna(r.growth_rate) else None,
                }
                for r in weekly.itertuples()
            ],
            "summary": trend_summary,
        },
        "kpis": kpis,
        "product_performance": {
            **top_bottom,
            "categories": categories,
            "trending": trending,
            "velocity": velocity,
        },
        "customer_segments": segments,
        "executive_summary": summary_text,
        "recommendations": recommendations,
    }
    return payload


def run_and_persist(source=None, source_label="Sample dataset",
                     out_path: Path = PROCESSED_DIR / "business_metrics.csv") -> dict:
    """CLI/offline convenience: run the pipeline and also flatten KPIs + trend to a CSV."""
    payload = run_pipeline(source, source_label)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for m in payload["revenue_trend"]["monthly"]:
        rows.append({"metric": "monthly_revenue", "period": m["period"], "value": m["revenue"]})
    for k in ("average_order_value", "total_revenue", "total_orders", "total_customers", "repeat_purchase_rate"):
        rows.append({"metric": k, "period": None, "value": payload["kpis"][k]})

    pd.DataFrame(rows).to_csv(out_path, index=False)
    return payload
