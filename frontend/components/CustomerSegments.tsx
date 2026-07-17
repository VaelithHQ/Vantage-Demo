"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { SegmentSummary } from "@/lib/types";
import { formatMoney } from "@/lib/format";
import SectionHeading from "./SectionHeading";

interface Props {
  segments: SegmentSummary[];
}

const SEGMENT_COLORS: Record<string, string> = {
  Champions: "#5A5A58",
  "Loyal Customers": "#747472",
  "Potential Loyalist": "#90908E",
  "New Customers": "#ACACAA",
  "At Risk": "#D5D5D3",
  Lost: "#FFFFFF",
};

function CustomTooltip({ active, payload }: any) {
  if (!active || !payload?.length) return null;
  const s: SegmentSummary = payload[0].payload;
  return (
    <div className="rounded-lg border border-line bg-paper-card px-3 py-2 text-xs shadow-md">
      <p className="font-medium text-ink">{s.segment}</p>
      <p className="text-ink-soft">
        {s.customers.toLocaleString()} customers ({(s.share * 100).toFixed(1)}%)
      </p>
      <p className="text-ink-soft">Total spend: {formatMoney(s.total_monetary)}</p>
    </div>
  );
}

export default function CustomerSegments({ segments }: Props) {
  const total = segments.reduce((sum, s) => sum + s.customers, 0);

  return (
    <section className="border-b border-line bg-paper">
      <div className="mx-auto max-w-6xl px-6 py-16">
        <SectionHeading
          title="Customer Segments"
          subtitle="RFM: rule-based recency / frequency / monetary scoring — not a trained model, no confidence scores."
        />

        <div className="mt-8 grid gap-10 lg:grid-cols-[280px_1fr] lg:items-center">
          <div className="relative h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={segments}
                  dataKey="customers"
                  nameKey="segment"
                  innerRadius={65}
                  outerRadius={100}
                  paddingAngle={2}
                  strokeWidth={0}
                >
                  {segments.map((s) => (
                    <Cell key={s.segment} fill={SEGMENT_COLORS[s.segment] || "#8C8C8A"} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} wrapperStyle={{ zIndex: 40, outline: "none" }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 z-0 flex flex-col items-center justify-center">
              <p className="numeric text-2xl text-ink">{total.toLocaleString()}</p>
              <p className="text-xs text-slate">customers</p>
            </div>
          </div>

          <ul className="grid gap-3 sm:grid-cols-2">
            {segments.map((s) => (
              <li key={s.segment} className="flex items-start gap-3 border-b border-line-soft pb-3">
                <span
                  className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: SEGMENT_COLORS[s.segment] || "#8C8C8A" }}
                />
                <div className="flex-1">
                  <p className="text-sm font-medium text-ink">{s.segment}</p>
                  <p className="text-xs text-slate">
                    {s.customers.toLocaleString()} customers · {(s.share * 100).toFixed(1)}% ·{" "}
                    {formatMoney(s.total_monetary)}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
