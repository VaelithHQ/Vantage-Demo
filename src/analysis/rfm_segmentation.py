"""
Customer Segmentation (RFM).

IMPORTANT — this is a rule-based analytical technique, not a trained model.
Recency, Frequency, and Monetary value are each bucketed into quintiles
(1-5) using simple rank-based thresholds computed directly from the data
in this run. Segment labels are then assigned from the summed R+F+M score
using fixed, human-authored rules. There is no fitting, no training set,
no probability estimate, and no "confidence score" — every number here is
a deterministic function of the input data. This distinction should stay
explicit anywhere RFM is described in client-facing material.
"""
import pandas as pd

from src.utils.config import NEW_CUSTOMER_WINDOW_DAYS, RFM_QUANTILES


def _quintile_score(series: pd.Series, ascending_is_better: bool) -> pd.Series:
    """
    Rank-based quintile bucketing (1-5). Ties are handled by averaging rank
    so scores stay stable even with many equal values in small datasets.
    """
    ranks = series.rank(method="average", ascending=ascending_is_better)
    try:
        scores = pd.qcut(ranks, RFM_QUANTILES, labels=False, duplicates="drop") + 1
        # pd.qcut can return fewer bins than requested if the data is too uniform;
        # rescale onto a 1-5 range regardless of how many distinct bins it found.
        max_bin = scores.max()
        if max_bin and max_bin != RFM_QUANTILES:
            scores = ((scores - 1) / (max_bin - 1) * (RFM_QUANTILES - 1) + 1).round() if max_bin > 1 else scores.fillna(3)
        return scores.fillna(3).astype(int)
    except ValueError:
        # degenerate case: not enough distinct values to bucket at all
        return pd.Series(3, index=series.index)


def _segment_label(row) -> str:
    if row["is_new_customer"]:
        return "New Customers"
    score = row["rfm_score"]
    if score >= 12:
        return "Champions"
    if score >= 9:
        return "Loyal Customers"
    if score >= 7:
        return "Potential Loyalist"
    if score >= 5:
        return "At Risk"
    return "Lost"


def compute_rfm(order_fact: pd.DataFrame) -> pd.DataFrame:
    if order_fact.empty:
        return pd.DataFrame(columns=[
            "customer_unique_id", "recency_days", "frequency", "monetary",
            "r_score", "f_score", "m_score", "rfm_score", "segment",
        ])

    as_of = order_fact["order_date"].max()

    per_customer = order_fact.groupby("customer_unique_id").agg(
        last_order_date=("order_date", "max"),
        first_order_date=("order_date", "min"),
        frequency=("order_id", "nunique"),
        monetary=("order_revenue", "sum"),
    ).reset_index()

    per_customer["recency_days"] = (as_of - per_customer["last_order_date"]).dt.days
    per_customer["is_new_customer"] = (
        (as_of - per_customer["first_order_date"]).dt.days <= NEW_CUSTOMER_WINDOW_DAYS
    )

    # Recency: FEWER days since last order = better, so ascending_is_better=True
    # (lowest recency_days gets rank 1, which we still want to map to score 5 -> best)
    per_customer["r_score"] = _quintile_score(per_customer["recency_days"], ascending_is_better=True)
    per_customer["f_score"] = _quintile_score(per_customer["frequency"], ascending_is_better=False)
    per_customer["m_score"] = _quintile_score(per_customer["monetary"], ascending_is_better=False)

    per_customer["rfm_score"] = per_customer["r_score"] + per_customer["f_score"] + per_customer["m_score"]
    per_customer["segment"] = per_customer.apply(_segment_label, axis=1)

    return per_customer[[
        "customer_unique_id", "recency_days", "frequency", "monetary",
        "r_score", "f_score", "m_score", "rfm_score", "segment",
    ]]


def segment_summary(rfm_df: pd.DataFrame) -> list[dict]:
    if rfm_df.empty:
        return []
    total = len(rfm_df)
    agg = rfm_df.groupby("segment", as_index=False).agg(
        customers=("customer_unique_id", "count"),
        total_monetary=("monetary", "sum"),
        avg_monetary=("monetary", "mean"),
    ).sort_values("customers", ascending=False)

    order = ["Champions", "Loyal Customers", "Potential Loyalist", "New Customers", "At Risk", "Lost"]
    agg["_order"] = agg["segment"].apply(lambda s: order.index(s) if s in order else 99)
    agg = agg.sort_values("_order").drop(columns="_order")

    return [
        {
            "segment": r.segment,
            "customers": int(r.customers),
            "share": round(r.customers / total, 4),
            "total_monetary": round(float(r.total_monetary), 2),
            "avg_monetary": round(float(r.avg_monetary), 2),
        }
        for r in agg.itertuples()
    ]
