"use client";

// Same flag used by Hero.tsx and page.tsx — kept in sync so the button's
// wording matches what it actually does (preview vs. download).
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

interface Props {
  onExport: () => void;
  isExporting: boolean;
}

export default function ExportSection({ onExport, isExporting }: Props) {
  return (
    <section className="bg-paper-card">
      <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-6 py-16 sm:flex-row sm:items-center">
        <div>
          <h2 className="font-display text-xl font-semibold text-ink">Take this to your next meeting</h2>
          <p className="mt-1 text-sm text-slate">
            Full report as a PDF — cover, summary, trends, KPIs, product performance, segments, and
            prioritized recommendations.
          </p>
        </div>
        <button
          onClick={onExport}
          disabled={isExporting}
          className="whitespace-nowrap rounded-lg bg-ink px-6 py-3 text-sm font-medium text-on-ink transition-colors hover:bg-ink/90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isExporting ? "Building PDF…" : DEMO_MODE ? "View PDF report" : "Export to PDF"}
        </button>
      </div>
    </section>
  );
}
