import { Kpis } from "@/lib/types";
import { formatMoney, formatPct, titleCase } from "@/lib/format";
import SectionHeading from "./SectionHeading";

interface Props {
  kpis: Kpis;
}

function StatCard({ label, value, sublabel }: { label: string; value: string; sublabel?: string }) {
  return (
    <div className="rounded-xl border border-line bg-paper-card p-5 shadow-[0_1px_2px_rgba(0,0,0,0.3)]">
      <p className="text-xs uppercase tracking-wider text-slate">{label}</p>
      <p className="numeric mt-2 text-2xl text-ink">{value}</p>
      {sublabel && <p className="mt-1 text-xs text-slate">{sublabel}</p>}
    </div>
  );
}

export default function KpiRow({ kpis }: Props) {
  return (
    <section className="border-b border-line bg-paper">
      <div className="mx-auto max-w-6xl px-6 py-16">
        <SectionHeading title="At a Glance" />
        <div className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <StatCard label="Average Order Value" value={formatMoney(kpis.average_order_value)} />
          <StatCard
            label="Customers"
            value={kpis.total_customers.toLocaleString()}
            sublabel={`${kpis.repeat_customers.toLocaleString()} repeat`}
          />
          <StatCard label="Repeat Purchase Rate" value={formatPct(kpis.repeat_purchase_rate)} />
          <StatCard
            label="Top Category"
            value={titleCase(kpis.top_category)}
            sublabel={formatMoney(kpis.top_category_revenue)}
          />
        </div>
      </div>
    </section>
  );
}
