import { ProductPerformance } from "@/lib/types";
import { formatMoney, titleCase } from "@/lib/format";
import SectionHeading from "./SectionHeading";

interface Props {
  productPerformance: ProductPerformance;
}

function ProductTable({
  title,
  rows,
  accent,
}: {
  title: string;
  rows: ProductPerformance["top_products"];
  accent: "signal" | "redline";
}) {
  return (
    <div>
      <h3 className="font-mono text-xs uppercase tracking-wider text-slate">{title}</h3>
      <table className="mt-3 w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-slate">
            <th className="py-2 pr-3 font-normal">Product</th>
            <th className="py-2 pr-3 font-normal">Category</th>
            <th className="py-2 pr-3 text-right font-normal">Revenue</th>
            <th className="py-2 text-right font-normal">Units</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.product_id} className="border-b border-line-soft">
              <td className="py-2 pr-3 font-mono text-xs text-ink-soft">
                {p.product_id.slice(0, 14)}…
              </td>
              <td className="py-2 pr-3 text-ink-soft">{titleCase(p.category)}</td>
              <td
                className={`numeric py-2 pr-3 text-right ${
                  accent === "signal" ? "text-signal" : "text-redline"
                }`}
              >
                {formatMoney(p.revenue)}
              </td>
              <td className="numeric py-2 text-right text-ink-soft">{p.units_sold}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ProductPerformanceTable({ productPerformance }: Props) {
  const { top_products, bottom_products, trending } = productPerformance;
  return (
    <section className="border-b border-line bg-paper-card">
      <div className="mx-auto max-w-6xl px-6 py-16">
        <SectionHeading
          title="Product Performance"
          subtitle="Historical revenue and unit sales — velocity based on actual sales pace, not predicted demand."
        />

        <div className="mt-8 grid gap-10 lg:grid-cols-2">
          <ProductTable title="Top 10 by revenue" rows={top_products} accent="signal" />
          <ProductTable title="Bottom 5 by revenue" rows={bottom_products} accent="redline" />
        </div>

        {(trending.trending_up.length > 0 || trending.trending_down.length > 0) && (
          <div className="mt-10 grid gap-6 border-t border-line pt-8 sm:grid-cols-2">
            {trending.trending_up.length > 0 && (
              <div>
                <h4 className="font-mono text-xs uppercase tracking-wider text-signal">
                  Trending up (30d vs prior 30d)
                </h4>
                <ul className="mt-3 space-y-2 text-sm">
                  {trending.trending_up.slice(0, 5).map((p) => (
                    <li key={p.product_id} className="flex justify-between text-ink-soft">
                      <span>{titleCase(p.category)}</span>
                      <span className="numeric text-signal">+{(p.pct_change * 100).toFixed(0)}%</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {trending.trending_down.length > 0 && (
              <div>
                <h4 className="font-mono text-xs uppercase tracking-wider text-redline">
                  Trending down (30d vs prior 30d)
                </h4>
                <ul className="mt-3 space-y-2 text-sm">
                  {trending.trending_down.slice(0, 5).map((p) => (
                    <li key={p.product_id} className="flex justify-between text-ink-soft">
                      <span>{titleCase(p.category)}</span>
                      <span className="numeric text-redline">{(p.pct_change * 100).toFixed(0)}%</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
