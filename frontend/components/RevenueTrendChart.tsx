"use client";

import {
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MonthlyPoint, TrendSummary } from "@/lib/types";
import { formatMoney, formatMoneyCompact, formatMonthLabel, formatPct } from "@/lib/format";
import SectionHeading from "./SectionHeading";

interface Props {
  monthly: MonthlyPoint[];
  summary: TrendSummary;
}

function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  const point: MonthlyPoint = payload[0].payload;
  return (
    <div className="rounded-lg border border-line bg-paper-card px-3 py-2 text-xs shadow-md">
      <p className="font-mono font-medium text-ink">{formatMonthLabel(label)}</p>
      <p className="mt-1 text-ink-soft">
        Revenue: <span className="numeric text-ink">{formatMoney(point.revenue)}</span>
      </p>
      <p className="text-ink-soft">
        Orders: <span className="numeric text-ink">{point.orders}</span>
      </p>
      {point.growth_rate !== null && (
        <p className={point.growth_rate >= 0 ? "text-signal" : "text-redline"}>
          Growth: <span className="numeric">{formatPct(point.growth_rate, { signed: true })}</span>
        </p>
      )}
      {point.is_partial && <p className="mt-1 text-slate">Month in progress — partial data</p>}
    </div>
  );
}

export default function RevenueTrendChart({ monthly, summary }: Props) {
  return (
    <section className="border-b border-line bg-paper-card">
      <div className="mx-auto max-w-6xl px-6 py-16">
        <div className="flex flex-wrap items-baseline justify-between gap-4">
          <SectionHeading
            title="Revenue Trends"
            subtitle="Monthly revenue, historical only — no forecasting."
          />
          <div className="text-right">
            <p className="font-mono text-2xl text-ink">{formatMoney(summary.latest_revenue)}</p>
            <p className="text-xs text-slate">
              {summary.latest_period}
              {summary.latest_growth_rate !== null && (
                <span className={summary.latest_growth_rate >= 0 ? "text-signal" : "text-redline"}>
                  {" "}
                  ({formatPct(summary.latest_growth_rate, { signed: true })} vs prior month)
                </span>
              )}
            </p>
          </div>
        </div>

        <div className="mt-8 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={monthly} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="#2C2C2E" strokeDasharray="2 4" />
              <XAxis
                dataKey="period"
                tickFormatter={formatMonthLabel}
                tick={{ fontSize: 11, fill: "#8C8C8A", fontFamily: "var(--font-mono)" }}
                axisLine={{ stroke: "#2C2C2E" }}
                tickLine={false}
              />
              <YAxis
                tickFormatter={(v) => formatMoneyCompact(v)}
                tick={{ fontSize: 11, fill: "#8C8C8A", fontFamily: "var(--font-mono)" }}
                axisLine={false}
                tickLine={false}
                width={64}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(242,242,240,0.05)" }} />
              <Bar dataKey="revenue" radius={[2, 2, 0, 0]} maxBarSize={36}>
                {monthly.map((m, i) => (
                  <Cell key={i} fill={m.is_partial ? "#3A3A3A" : "#F2F2F0"} />
                ))}
              </Bar>
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        {summary.latest_period_is_partial && (
          <p className="mt-3 text-xs text-slate">
            <span className="inline-block h-2 w-2 bg-line align-middle" /> {" "}
            {summary.partial_period_label} is still in progress and shown for reference, but excluded
            from the growth-rate figure above.
          </p>
        )}
      </div>
    </section>
  );
}
