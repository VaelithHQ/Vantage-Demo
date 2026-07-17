"""
Central configuration for the Business Health Scanner pipeline.
Keep column names, file names, and business thresholds here so the
ETL and analysis modules never hardcode them twice.
"""
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SAMPLE_DIR = RAW_DIR / "sample"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Canonical file names we look for on upload (case-insensitive, flexible match)
EXPECTED_FILES = {
    "orders": ["olist_orders_dataset", "orders"],
    "order_items": ["olist_order_items_dataset", "order_items"],
    "order_payments": ["olist_order_payments_dataset", "order_payments"],
    "products": ["olist_products_dataset", "products"],
    "customers": ["olist_customers_dataset", "customers"],
    "category_translation": ["product_category_name_translation", "category_translation"],
}

DELIVERED_STATUS = "delivered"

# RFM: rule-based quintile scoring. 5 = best, 1 = worst for each dimension,
# except Recency where a LOW day-count is best (so recency score is inverted).
RFM_QUANTILES = 5

# Segment thresholds are defined on the *sum* of R+F+M scores (range 3-15).
# This is standard, explicit rule-based RFM logic — no model is fit to the data.
RFM_SEGMENT_RULES = [
    # (label, min_score, max_score, extra_rule)
    ("Champions", 12, 15, None),
    ("Loyal Customers", 9, 11, None),
    ("Potential Loyalist", 7, 8, None),
    ("At Risk", 5, 6, None),
    ("New Customers", 3, 15, "recent_first_order"),  # overrides score bucket if true
    ("Lost", 3, 4, None),
]

# A customer counts as "New" if their first-ever order fell inside this
# trailing window (days), regardless of RFM score — they haven't had time
# to build frequency/monetary history yet.
NEW_CUSTOMER_WINDOW_DAYS = 60

# "Slow-moving" vs "fast-moving" product velocity, in units sold per 30 days
VELOCITY_FAST_THRESHOLD = 3.0   # units / 30 days and above -> fast-moving
VELOCITY_SLOW_THRESHOLD = 0.5   # units / 30 days and below -> slow-moving

# Trending up/down: % change in units sold, most-recent-30d window vs prior-30d window
TRENDING_CHANGE_THRESHOLD = 0.20  # +/-20% to be labeled trending up/down

TOP_N_PRODUCTS = 10
BOTTOM_N_PRODUCTS = 5
TOP_N_RECOMMENDATIONS = 10


@dataclass
class RunMeta:
    """Metadata about a single analysis run, surfaced in the UI + PDF."""
    source_label: str = "Uploaded data"
    generated_at: str = ""
    period_start: str = ""
    period_end: str = ""
    n_orders: int = 0
    n_customers: int = 0
    warnings: list = field(default_factory=list)
