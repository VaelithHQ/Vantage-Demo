"""
Revenue Trends — weekly/monthly revenue and period-over-period growth.
Rule-based aggregation only; no forecasting or extrapolation.
"""
import pandas as pd


def monthly_revenue(order_fact: pd.DataFrame) -> pd.DataFrame:
    df = order_fact.copy()
    df["period"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    out = (
        df.groupby("period", as_index=False)
        .agg(revenue=("order_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("period")
    )
    out["growth_rate"] = out["revenue"].pct_change()
    return out


def weekly_revenue(order_fact: pd.DataFrame) -> pd.DataFrame:
    df = order_fact.copy()
    df["period"] = df["order_date"].dt.to_period("W").dt.start_time
    out = (
        df.groupby("period", as_index=False)
        .agg(revenue=("order_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("period")
    )
    out["growth_rate"] = out["revenue"].pct_change()
    return out


def summarize_trend(monthly: pd.DataFrame, max_order_date: pd.Timestamp | None = None) -> dict:
    """
    Latest-period headline numbers used by KPIs / executive summary.

    Guards against a specific, easy-to-miss mistake: if the most recent
    calendar month in the data is still "in progress" relative to the
    latest order date (e.g. data ends mid-month), its revenue will look
    like a sharp decline purely because the month isn't over yet — not
    because business actually slowed down. When that's the case, the
    partial month stays in the chart data (flagged `is_partial`) but the
    headline growth figure is calculated off the last *complete* month
    instead, so the executive summary doesn't report a false decline.
    """
    if len(monthly) == 0:
        return {
            "latest_period": None, "latest_revenue": 0.0, "latest_growth_rate": None,
            "total_revenue": 0.0, "period_count": 0, "latest_period_is_partial": False,
        }

    monthly = monthly.copy()
    is_partial_latest = False
    if max_order_date is not None:
        last_period_start = monthly.iloc[-1]["period"]
        month_end = (last_period_start + pd.offsets.MonthEnd(1))
        days_in_month = month_end.day
        days_covered = (max_order_date - last_period_start).days + 1
        # treat as partial if data covers less than ~90% of the calendar month
        is_partial_latest = days_covered < days_in_month * 0.9

    headline_row = monthly.iloc[-2] if (is_partial_latest and len(monthly) >= 2) else monthly.iloc[-1]
    latest_growth = headline_row["growth_rate"]

    return {
        "latest_period": headline_row["period"].strftime("%Y-%m"),
        "latest_revenue": float(headline_row["revenue"]),
        "latest_growth_rate": float(latest_growth) if pd.notna(latest_growth) else None,
        "total_revenue": float(monthly["revenue"].sum()),
        "period_count": len(monthly),
        "latest_period_is_partial": bool(is_partial_latest),
        "partial_period_label": monthly.iloc[-1]["period"].strftime("%Y-%m") if is_partial_latest else None,
    }
