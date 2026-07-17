"""
Product & Sales Performance.

"Trending up/down" and "fast/slow-moving" are both explicitly historical,
rule-based comparisons (most-recent-30-days window vs the prior 30-day
window; units sold per 30 days) — not predictions of future behavior.
"""
import pandas as pd

from src.utils.config import (
    BOTTOM_N_PRODUCTS,
    TOP_N_PRODUCTS,
    TRENDING_CHANGE_THRESHOLD,
    VELOCITY_FAST_THRESHOLD,
    VELOCITY_SLOW_THRESHOLD,
)


def top_bottom_products(item_fact: pd.DataFrame) -> dict:
    agg = (
        item_fact.groupby(["product_id", "product_category_name_english"], as_index=False)
        .agg(revenue=("line_revenue", "sum"), units_sold=("order_id", "count"))
    )
    by_revenue = agg.sort_values("revenue", ascending=False)

    top = by_revenue.head(TOP_N_PRODUCTS)
    bottom = by_revenue.tail(BOTTOM_N_PRODUCTS).sort_values("revenue")

    def _rows(df):
        return [
            {
                "product_id": r.product_id,
                "category": r.product_category_name_english,
                "revenue": round(float(r.revenue), 2),
                "units_sold": int(r.units_sold),
            }
            for r in df.itertuples()
        ]

    return {"top_products": _rows(top), "bottom_products": _rows(bottom)}


def category_breakdown(item_fact: pd.DataFrame) -> list[dict]:
    agg = (
        item_fact.groupby("product_category_name_english", as_index=False)
        .agg(revenue=("line_revenue", "sum"), units_sold=("order_id", "count"),
             distinct_products=("product_id", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    total = agg["revenue"].sum()
    return [
        {
            "category": r.product_category_name_english,
            "revenue": round(float(r.revenue), 2),
            "revenue_share": round(float(r.revenue) / total, 4) if total else 0.0,
            "units_sold": int(r.units_sold),
            "distinct_products": int(r.distinct_products),
        }
        for r in agg.itertuples()
    ]


def trending_products(item_fact: pd.DataFrame) -> dict:
    """Compare units sold in the most recent 30-day window vs the prior 30-day window."""
    if item_fact.empty:
        return {"trending_up": [], "trending_down": []}

    max_date = item_fact["order_date"].max()
    recent_start = max_date - pd.Timedelta(days=30)
    prior_start = max_date - pd.Timedelta(days=60)

    recent = item_fact[item_fact["order_date"] > recent_start]
    prior = item_fact[(item_fact["order_date"] > prior_start) & (item_fact["order_date"] <= recent_start)]

    recent_units = recent.groupby("product_id").size().rename("recent_units")
    prior_units = prior.groupby("product_id").size().rename("prior_units")
    names = item_fact.groupby("product_id")["product_category_name_english"].first()

    combined = pd.concat([recent_units, prior_units], axis=1).fillna(0)
    combined = combined.join(names)
    # only consider products with at least some baseline volume to avoid noise from 1-unit flukes
    combined = combined[(combined["recent_units"] + combined["prior_units"]) >= 3]

    combined["pct_change"] = (combined["recent_units"] - combined["prior_units"]) / combined["prior_units"].replace(0, 1)

    up = combined[combined["pct_change"] >= TRENDING_CHANGE_THRESHOLD].sort_values("pct_change", ascending=False)
    down = combined[combined["pct_change"] <= -TRENDING_CHANGE_THRESHOLD].sort_values("pct_change")

    def _rows(df):
        # NOTE: use bracket access, not attribute access, for pct_change —
        # pandas Series already defines a .pct_change() method, so
        # row.pct_change would silently return that method, not our column.
        return [
            {
                "product_id": idx,
                "category": row["product_category_name_english"],
                "recent_units": int(row["recent_units"]),
                "prior_units": int(row["prior_units"]),
                "pct_change": round(float(row["pct_change"]), 3),
            }
            for idx, row in df.head(10).iterrows()
        ]

    return {"trending_up": _rows(up), "trending_down": _rows(down)}


def sales_velocity(item_fact: pd.DataFrame) -> dict:
    """Units sold per 30 days, over the product's full observed selling window."""
    if item_fact.empty:
        return {"fast_moving": [], "slow_moving": []}

    span_days = (item_fact["order_date"].max() - item_fact["order_date"].min()).days or 1
    span_periods = max(span_days / 30, 1)

    agg = item_fact.groupby(["product_id", "product_category_name_english"]).size().rename("units").reset_index()
    agg["velocity_per_30d"] = agg["units"] / span_periods

    fast = agg[agg["velocity_per_30d"] >= VELOCITY_FAST_THRESHOLD].sort_values("velocity_per_30d", ascending=False)
    slow = agg[agg["velocity_per_30d"] <= VELOCITY_SLOW_THRESHOLD].sort_values("velocity_per_30d")

    def _rows(df):
        return [
            {
                "product_id": r.product_id,
                "category": r.product_category_name_english,
                "velocity_per_30d": round(float(r.velocity_per_30d), 2),
            }
            for r in df.head(10).itertuples()
        ]

    return {"fast_moving": _rows(fast), "slow_moving": _rows(slow)}
