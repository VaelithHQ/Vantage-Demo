"""
Clean + model layer.

Two deliberate data-modeling decisions live here, both called out in the
project spec/README because they're the kind of judgment call that separates
"joined some CSVs" from actual data engineering:

1. RFM and revenue figures must roll up on `customer_unique_id`, not
   `customer_id` — Olist mints a fresh customer_id per order, so grouping
   on customer_id makes every customer look like a first-time buyer.

2. order_items and order_payments are both multi-row-per-order (line items,
   and payment installments/split methods). Joining them together directly
   fans out and inflates revenue. We build two separate fact grains instead:
      - order-grain fact  -> revenue trends, AOV, RFM Monetary
      - item-grain fact   -> product/category performance
   Both share the same delivered-only order filter so they stay consistent.
"""
from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from src.utils.config import DELIVERED_STATUS


@dataclass
class CleanResult:
    order_fact: pd.DataFrame     # 1 row per delivered order: revenue, customer, dates
    item_fact: pd.DataFrame      # 1 row per delivered order-line: product, category, price
    customers: pd.DataFrame      # deduped customer dimension
    products: pd.DataFrame       # deduped product dimension (with English category)
    warnings: List[str]


def _dedupe(df: pd.DataFrame, subset=None, label="") -> tuple[pd.DataFrame, str | None]:
    before = len(df)
    out = df.drop_duplicates(subset=subset)
    removed = before - len(out)
    warning = f"Removed {removed} duplicate row(s) from {label}." if removed else None
    return out, warning


def clean_and_model(tables: Dict[str, pd.DataFrame]) -> CleanResult:
    warnings: List[str] = []

    orders = tables["orders"].copy()
    order_items = tables["order_items"].copy()
    order_payments = tables["order_payments"].copy()
    products = tables["products"].copy()
    customers = tables["customers"].copy()
    category_translation = tables.get("category_translation")

    # ---- dtype validation ----
    date_cols = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in date_cols:
        if col in orders.columns:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")

    for col in ("price", "freight_value"):
        order_items[col] = pd.to_numeric(order_items[col], errors="coerce")
    order_payments["payment_value"] = pd.to_numeric(order_payments["payment_value"], errors="coerce")

    # ---- dedupe ----
    orders, w = _dedupe(orders, subset=["order_id"], label="orders"); warnings.append(w)
    order_items, w = _dedupe(
        order_items, subset=["order_id", "order_item_id"], label="order_items"
    ); warnings.append(w)
    order_payments, w = _dedupe(
        order_payments, subset=["order_id", "payment_sequential"], label="order_payments"
    ); warnings.append(w)
    products, w = _dedupe(products, subset=["product_id"], label="products"); warnings.append(w)
    customers, w = _dedupe(customers, subset=["customer_id"], label="customers"); warnings.append(w)

    # ---- missing values ----
    missing_category = products["product_category_name"].isna().sum()
    if missing_category:
        products["product_category_name"] = products["product_category_name"].fillna("uncategorized")
        warnings.append(
            f"{missing_category} product(s) had no category and were labeled 'uncategorized'."
        )

    # order_items rows with null price/product_id are unusable for revenue — drop, but log it
    bad_items = order_items["price"].isna() | order_items["product_id"].isna()
    if bad_items.any():
        warnings.append(f"Dropped {int(bad_items.sum())} order_item row(s) with missing price or product_id.")
        order_items = order_items[~bad_items]

    bad_payments = order_payments["payment_value"].isna()
    if bad_payments.any():
        warnings.append(f"Dropped {int(bad_payments.sum())} payment row(s) with missing payment_value.")
        order_payments = order_payments[~bad_payments]

    # ---- category translation (best effort, fallback to original) ----
    if category_translation is not None and not category_translation.empty:
        products = products.merge(category_translation, on="product_category_name", how="left")
        products["product_category_name_english"] = (
            products["product_category_name_english"].fillna(products["product_category_name"])
        )
    else:
        products["product_category_name_english"] = products["product_category_name"]

    # ---- filter: delivered orders only (spec rule, applies to both fact grains) ----
    total_orders = len(orders)
    delivered_orders = orders[orders["order_status"] == DELIVERED_STATUS].copy()
    warnings.append(
        f"Filtered to delivered orders only: {len(delivered_orders)} of {total_orders} "
        f"({len(delivered_orders) / total_orders:.0%}) retained."
    )

    # a handful of "delivered" orders may still have a null delivered_customer_date
    # (data entry gap) — keep the order (status is authoritative) but note it
    missing_delivered_date = delivered_orders["order_delivered_customer_date"].isna().sum()
    if missing_delivered_date:
        warnings.append(
            f"{missing_delivered_date} delivered order(s) had no delivered_customer_date recorded; "
            "purchase_timestamp is used for their trend/RFM placement instead."
        )

    # ---- customer_unique_id join: THE key correctness fix ----
    customers_small = customers[["customer_id", "customer_unique_id", "customer_city", "customer_state"]]
    delivered_orders = delivered_orders.merge(customers_small, on="customer_id", how="left")
    unmatched_customers = delivered_orders["customer_unique_id"].isna().sum()
    if unmatched_customers:
        warnings.append(
            f"{unmatched_customers} delivered order(s) had no matching customer record and were excluded."
        )
        delivered_orders = delivered_orders[delivered_orders["customer_unique_id"].notna()]

    # ---- order-grain fact: orders -> payments (pre-aggregated by order_id) ----
    payments_agg = (
        order_payments.groupby("order_id", as_index=False)["payment_value"].sum()
        .rename(columns={"payment_value": "order_revenue"})
    )
    order_fact = delivered_orders.merge(payments_agg, on="order_id", how="left")
    missing_payment = order_fact["order_revenue"].isna().sum()
    if missing_payment:
        warnings.append(
            f"{missing_payment} delivered order(s) had no matching payment record; "
            "excluded from revenue and AOV calculations."
        )
    order_fact = order_fact[order_fact["order_revenue"].notna()].copy()

    # effective date used for trending: prefer delivered_customer_date, fall back to purchase
    order_fact["order_date"] = order_fact["order_delivered_customer_date"].fillna(
        order_fact["order_purchase_timestamp"]
    )

    # ---- item-grain fact: orders -> order_items -> products ----
    item_fact = delivered_orders[[
        "order_id", "order_purchase_timestamp", "order_delivered_customer_date", "customer_unique_id",
    ]].copy()
    item_fact["order_date"] = item_fact["order_delivered_customer_date"].fillna(
        item_fact["order_purchase_timestamp"]
    )
    item_fact = item_fact.merge(order_items, on="order_id", how="inner")
    item_fact = item_fact.merge(
        products[["product_id", "product_category_name", "product_category_name_english"]],
        on="product_id", how="left",
    )
    item_fact["line_revenue"] = item_fact["price"]  # list price at line level (freight excluded from product performance)

    warnings = [w for w in warnings if w]

    return CleanResult(
        order_fact=order_fact,
        item_fact=item_fact,
        customers=customers,
        products=products,
        warnings=warnings,
    )
