"""
KPIs — Average Order Value, customer counts, repeat purchase rate,
revenue by category. All straightforward aggregations, deliberately
free of anything model-derived.
"""
import pandas as pd


def compute_kpis(order_fact: pd.DataFrame, item_fact: pd.DataFrame) -> dict:
    n_orders = order_fact["order_id"].nunique()
    total_revenue = order_fact["order_revenue"].sum()
    aov = total_revenue / n_orders if n_orders else 0.0

    n_customers = order_fact["customer_unique_id"].nunique()
    orders_per_customer = order_fact.groupby("customer_unique_id")["order_id"].nunique()
    repeat_customers = int((orders_per_customer > 1).sum())
    repeat_rate = repeat_customers / n_customers if n_customers else 0.0

    category_revenue = (
        item_fact.groupby("product_category_name_english", as_index=False)["line_revenue"]
        .sum()
        .sort_values("line_revenue", ascending=False)
    )
    top_category = category_revenue.iloc[0]["product_category_name_english"] if len(category_revenue) else None
    top_category_revenue = float(category_revenue.iloc[0]["line_revenue"]) if len(category_revenue) else 0.0

    return {
        "average_order_value": round(float(aov), 2),
        "total_revenue": round(float(total_revenue), 2),
        "total_orders": int(n_orders),
        "total_customers": int(n_customers),
        "repeat_customers": repeat_customers,
        "repeat_purchase_rate": round(float(repeat_rate), 4),
        "top_category": top_category,
        "top_category_revenue": round(top_category_revenue, 2),
        "revenue_by_category": [
            {"category": row.product_category_name_english, "revenue": round(float(row.line_revenue), 2)}
            for row in category_revenue.itertuples()
        ],
    }
