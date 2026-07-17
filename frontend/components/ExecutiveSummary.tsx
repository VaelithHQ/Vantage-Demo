"use client";

import { useState } from "react";
import { RunMeta } from "@/lib/types";
import SectionHeading from "./SectionHeading";

interface Props {
  summaryText: string;
  recommendations: string[];
  dataNotes: string[];
  meta: RunMeta;
}

export default function ExecutiveSummary({ summaryText, recommendations, dataNotes, meta }: Props) {
  const [notesOpen, setNotesOpen] = useState(false);

  return (
    <section className="border-b border-line bg-paper-card">
      <div className="mx-auto max-w-6xl px-6 py-16">
        <SectionHeading
          title="Executive Summary"
          subtitle="Generated from the figures above using templated logic — no language model in this path."
        />

        <div className="mt-6 rounded-xl border-l-4 border-ink bg-fog p-6">
          <p className="text-[15px] leading-relaxed text-ink-soft">{summaryText}</p>
        </div>

        {recommendations.length > 0 && (
          <div className="mt-10">
            <h3 className="font-mono text-xs uppercase tracking-wider text-slate">
              Recommendations, prioritized
            </h3>
            <ol className="mt-4 space-y-3">
              {recommendations.map((rec, i) => (
                <li key={i} className="flex gap-3 text-sm text-ink-soft">
                  <span className="numeric shrink-0 text-slate">{String(i + 1).padStart(2, "0")}</span>
                  <span>{rec}</span>
                </li>
              ))}
            </ol>
          </div>
        )}

        {dataNotes.length > 0 && (
          <div className="mt-10 border-t border-line pt-6">
            <button
              onClick={() => setNotesOpen((o) => !o)}
              className="flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-slate hover:text-ink"
            >
              <span>{notesOpen ? "▾" : "▸"}</span>
              Data quality notes ({dataNotes.length})
            </button>
            {notesOpen && (
              <ul className="mt-3 space-y-1.5 text-sm text-slate">
                {dataNotes.map((note, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-ash">·</span>
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            )}
            <p className="mt-3 text-xs text-slate">
              Source: {meta.source_label} · {meta.period_start} to {meta.period_end}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
