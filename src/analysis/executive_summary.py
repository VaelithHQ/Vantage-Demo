"""
Executive Summary — deterministic templated text generation.

Every sentence here is a Python f-string filled from numbers computed
elsewhere in the pipeline. There is no language model in this path: the
same input data always produces the same summary. This is intentional —
the product's premise is that clean data engineering + explicit business
rules is enough to produce something that reads like real analysis.
"""
from typing import Optional


def _fmt_money(x: float) -> str:
    return f"R$ {x:,.2f}"


def _fmt_pct(x: Optional[float]) -> str:
    if x is None:
        return "n/a"
    sign = "+" if x >= 0 else ""
    return f"{sign}{x * 100:.1f}%"


def build_executive_summary(trend_summary: dict, kpis: dict, segments: list[dict],
                             trending: dict, warnings: list[str]) -> str:
    lines = []

    # Revenue line
    growth = trend_summary.get("latest_growth_rate")
    period = trend_summary.get("latest_period", "the most recent period")
    if growth is not None:
        direction = "grew" if growth >= 0 else "declined"
        lines.append(
            f"Revenue {direction} {abs(growth) * 100:.1f}% "
            f"in {period}, reaching {_fmt_money(trend_summary['latest_revenue'])}."
        )
    else:
        lines.append(
            f"Revenue in {period} totaled {_fmt_money(trend_summary.get('latest_revenue', 0))}; "
            "not enough prior history yet to compute a period-over-period rate."
        )

    if trend_summary.get("latest_period_is_partial"):
        lines.append(
            f"Data for {trend_summary.get('partial_period_label')} is still incomplete "
            "(the month is in progress), so it's shown on the chart but excluded from the growth-rate figure above."
        )

    # Top category
    if kpis.get("top_category"):
        lines.append(
            f"{kpis['top_category'].replace('_', ' ').title()} is the leading category by revenue, "
            f"generating {_fmt_money(kpis['top_category_revenue'])} across the period covered."
        )

    # AOV + repeat rate
    lines.append(
        f"Average order value is {_fmt_money(kpis['average_order_value'])} across "
        f"{kpis['total_orders']:,} delivered orders from {kpis['total_customers']:,} customers, "
        f"with a repeat purchase rate of {kpis['repeat_purchase_rate'] * 100:.1f}%."
    )

    # At-risk / segment health
    seg_map = {s["segment"]: s for s in segments}
    at_risk = seg_map.get("At Risk")
    lost = seg_map.get("Lost")
    champions = seg_map.get("Champions")
    if at_risk or lost:
        at_risk_n = at_risk["customers"] if at_risk else 0
        lost_n = lost["customers"] if lost else 0
        lines.append(
            f"{at_risk_n:,} customers are At Risk based on declining recency and frequency, "
            f"and {lost_n:,} have already lapsed into the Lost segment based on the same rule-based scoring."
        )
    if champions:
        lines.append(
            f"{champions['customers']:,} customers qualify as Champions, contributing "
            f"{_fmt_money(champions['total_monetary'])} in total spend — the highest-value segment to protect."
        )

    # Trending products
    up = trending.get("trending_up", [])
    down = trending.get("trending_down", [])
    if up:
        lines.append(
            f"{len(up)} product(s) are trending up over the last 30 days versus the prior 30, "
            f"led by category {up[0]['category'].replace('_', ' ').title()}."
        )
    if down:
        lines.append(
            f"{len(down)} product(s) are trending down over the same comparison window and "
            "warrant a stock or pricing review."
        )

    if warnings:
        lines.append(
            f"Note: {len(warnings)} data quality adjustment(s) were made during processing "
            "(see the data notes below) — all figures above reflect the cleaned dataset."
        )

    return " ".join(lines)


def build_recommendations(trend_summary: dict, kpis: dict, segments: list[dict],
                           trending: dict, velocity: dict, top_bottom: dict) -> list[str]:
    """
    Top 10 prioritized, plain-language recommendations. Ordered roughly by
    likely business impact: revenue-threatening issues first, opportunities
    to double down second, operational cleanup last.
    """
    recs: list[str] = []
    seg_map = {s["segment"]: s for s in segments}

    at_risk = seg_map.get("At Risk")
    if at_risk and at_risk["customers"] > 0:
        recs.append(
            f"Launch a win-back campaign for the {at_risk['customers']:,} At-Risk customers "
            f"(historically worth {_fmt_money(at_risk['total_monetary'])} combined) before they lapse into Lost."
        )

    lost = seg_map.get("Lost")
    if lost and lost["customers"] > 0:
        recs.append(
            f"Consider a low-cost reactivation offer for the {lost['customers']:,} Lost customers — "
            "even a modest recovery rate is cheaper than acquiring new customers of equal value."
        )

    champions = seg_map.get("Champions")
    if champions and champions["customers"] > 0:
        recs.append(
            f"Protect the {champions['customers']:,} Champions segment with a loyalty perk or early access "
            f"program — they already represent {_fmt_money(champions['total_monetary'])} in total spend."
        )

    growth = trend_summary.get("latest_growth_rate")
    if growth is not None and growth < 0:
        recs.append(
            f"Investigate the {_fmt_pct(growth)} revenue decline in {trend_summary.get('latest_period')} "
            "before it compounds into next period — check for stockouts, pricing changes, or ad spend shifts."
        )

    if kpis.get("top_category"):
        recs.append(
            f"Double down on {kpis['top_category'].replace('_', ' ').title()} with expanded assortment or "
            "featured placement — it's the current revenue leader by category."
        )

    for p in trending.get("trending_down", [])[:2]:
        recs.append(
            f"Review pricing or listing quality for product {p['product_id'][:12]}… "
            f"({p['category'].replace('_', ' ').title()}) — units sold dropped "
            f"{_fmt_pct(p['pct_change'])} over the last 30 days."
        )

    for p in trending.get("trending_up", [])[:2]:
        recs.append(
            f"Increase stock on hand for product {p['product_id'][:12]}… "
            f"({p['category'].replace('_', ' ').title()}) — units sold rose "
            f"{_fmt_pct(p['pct_change'])} over the last 30 days and may be undersupplied."
        )

    slow = velocity.get("slow_moving", [])
    if slow:
        recs.append(
            f"Reassess {len(slow)} slow-moving product(s) (under 0.5 units/30 days) for markdown, bundling, "
            "or discontinuation to free up working capital."
        )

    if kpis.get("repeat_purchase_rate", 1) < 0.20:
        recs.append(
            f"Repeat purchase rate is {kpis['repeat_purchase_rate'] * 100:.1f}%, below a healthy benchmark — "
            "test a post-purchase email flow or a second-order discount to build repeat behavior."
        )

    bottom = top_bottom.get("bottom_products", [])
    if bottom:
        recs.append(
            f"Audit the {len(bottom)} lowest-revenue products for whether they're worth the catalog space, "
            "shipping complexity, or ad spend they currently receive."
        )

    return recs[:10]
