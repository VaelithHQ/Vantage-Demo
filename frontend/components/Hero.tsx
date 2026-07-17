"use client";

import { useCallback, useRef, useState } from "react";
import { REQUIRED_UPLOAD_KEYS, UploadKey, matchUploadKey } from "@/lib/types";

// This is the dedicated demo-repo copy: locked by default, on purpose.
// Demo mode is ON unless NEXT_PUBLIC_DEMO_MODE is explicitly set to "false" —
// so if the env var is ever missing (forgotten host config, etc.), this
// fails safe into the locked state instead of silently opening up. This
// only hides the upload UI — the real enforcement lives server-side in
// src/api/main.py, which defaults the same way for the same reason.
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

interface HeroProps {
  matchedFiles: Partial<Record<UploadKey, File>>;
  onFilesAdded: (files: File[]) => void;
  onRemoveFile: (key: UploadKey) => void;
  onAnalyze: () => void;
  onTrySample: () => void;
  isLoading: boolean;
  error: string | null;
  hasResults: boolean;
}

const LABELS: Record<UploadKey, string> = {
  orders: "Orders",
  order_items: "Order Items",
  order_payments: "Payments",
  products: "Products",
  customers: "Customers",
  category_translation: "Category Names",
};

function FileRow({
  label,
  file,
  optional,
  onRemove,
}: {
  label: string;
  file: File | undefined;
  optional?: boolean;
  onRemove: () => void;
}) {
  return (
    <li className="flex items-center justify-between py-2 text-sm">
      <span className="flex items-center gap-2.5">
        <span
          className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[9px] ${
            file ? "bg-ink text-on-ink" : "border border-line text-transparent"
          }`}
        >
          ✓
        </span>
        <span className={file ? "text-ink" : "text-slate"}>
          {label}
          {optional && <span className="text-ash text-xs"> (optional)</span>}
        </span>
      </span>
      {file ? (
        <button
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="truncate max-w-[130px] font-mono text-xs text-slate hover:text-ink"
          title="Remove"
        >
          {file.name} ✕
        </button>
      ) : (
        <span className="text-xs text-ash">—</span>
      )}
    </li>
  );
}

export default function Hero({
  matchedFiles,
  onFilesAdded,
  onRemoveFile,
  onAnalyze,
  onTrySample,
  isLoading,
  error,
  hasResults,
}: HeroProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    (fileList: FileList | null) => {
      if (!fileList) return;
      onFilesAdded(Array.from(fileList));
    },
    [onFilesAdded]
  );

  const allRequiredPresent = REQUIRED_UPLOAD_KEYS.every((k) => matchedFiles[k]);

  return (
    <header>
      {/* Simple, quiet nav — brand mark only, no exposed metadata */}
      <nav className="border-b border-line bg-paper-card">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <img src="/vaelith-logo.svg" alt="Vaelith" className="h-7 w-7" />
            <span className="font-display text-lg font-semibold tracking-tight text-ink">Vaelith</span>
          </div>
          <span className="hidden text-xs uppercase tracking-wide text-slate sm:inline">
            Business Health Scanner
          </span>
        </div>
      </nav>

      <div className="bg-paper">
        <div className="mx-auto max-w-6xl px-6 py-16 sm:py-24">
          <div className="grid gap-14 lg:grid-cols-[1.05fr_1fr] lg:items-center">
            <div>
              <span className="inline-block rounded-full bg-ink px-3.5 py-1.5 text-xs font-medium tracking-wide text-on-ink">
                Engineering Clarity from Complexity
              </span>
              <h1 className="mt-6 font-display text-4xl font-semibold leading-[1.12] text-ink sm:text-5xl">
                See your business the way your ledger sees it.
              </h1>
              <p className="mt-5 max-w-lg text-base leading-relaxed text-ink-soft">
                {DEMO_MODE ? (
                  <>
                    Explore a full report generated from a sample dataset — the same clean,
                    rule-based read on revenue trends, product performance, and customer
                    segments this product hands back for any store&apos;s real data.
                  </>
                ) : (
                  <>
                    Upload your orders, items, payments, products, and customer files.
                    We&apos;ll clean and join them, then hand back revenue trends, product
                    performance, and customer segments — as a clear read, not a prediction.
                  </>
                )}
              </p>

              <ul className="mt-10 space-y-3 border-t border-line pt-8">
                {[
                  "Filters automatically to delivered orders only",
                  "Rule-based RFM segmentation — no black box, no confidence scores",
                  "One-click PDF export, ready to share with stakeholders",
                ].map((line) => (
                  <li key={line} className="flex items-start gap-3 text-sm text-ink-soft">
                    <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-ink text-[9px] text-on-ink">
                      ✓
                    </span>
                    {line}
                  </li>
                ))}
              </ul>
            </div>

            {/* Upload card */}
            <div className="rounded-xl border border-line bg-paper-card p-7 shadow-[0_1px_2px_rgba(0,0,0,0.3),0_8px_24px_rgba(0,0,0,0.4)]">
              {DEMO_MODE ? (
                <>
                  <h2 className="font-display text-lg font-semibold text-ink">Live demo</h2>
                  <p className="mt-1 text-sm text-slate">
                    This public demo runs on a bundled sample dataset — uploading your own data
                    isn&apos;t available here.
                  </p>

                  <div className="mt-6 rounded-lg border border-line-soft bg-fog px-4 py-6 text-center">
                    <p className="text-sm text-ink-soft">
                      ~500 orders · 90 products · 260 customers
                    </p>
                    <p className="mt-1 text-xs text-slate">Synthetic e-commerce data, generated for this demo</p>
                  </div>

                  {error && (
                    <p className="mt-4 rounded-md border border-line bg-fog px-3 py-2 text-sm text-ink">
                      {error}
                    </p>
                  )}

                  <button
                    onClick={onTrySample}
                    disabled={isLoading}
                    className="mt-6 w-full rounded-lg bg-ink px-4 py-3 text-sm font-medium text-on-ink transition-colors hover:bg-ink/90 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isLoading ? "Analyzing…" : hasResults ? "Re-run demo" : "Run the live demo"}
                  </button>
                </>
              ) : (
                <>
                  <h2 className="font-display text-lg font-semibold text-ink">Upload your sales data</h2>
                  <p className="mt-1 text-sm text-slate">
                    Five files, .xlsx or .csv — drop them all at once, we&apos;ll sort them out.
                  </p>

                  <div
                    onDragOver={(e) => {
                      e.preventDefault();
                      setIsDragging(true);
                    }}
                    onDragLeave={() => setIsDragging(false)}
                    onDrop={(e) => {
                      e.preventDefault();
                      setIsDragging(false);
                      handleFiles(e.dataTransfer.files);
                    }}
                    onClick={() => inputRef.current?.click()}
                    className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-4 py-9 text-center transition-colors ${
                      isDragging ? "border-ink bg-fog" : "border-line hover:border-ink/40 hover:bg-paper"
                    }`}
                  >
                    <p className="text-sm text-ink-soft">
                      <span className="font-medium text-ink">Click to browse</span> or drag files here
                    </p>
                    <input
                      ref={inputRef}
                      type="file"
                      multiple
                      accept=".xlsx,.xls,.csv"
                      className="hidden"
                      onChange={(e) => handleFiles(e.target.files)}
                    />
                  </div>

                  <ul className="mt-1 divide-y divide-line-soft">
                    {REQUIRED_UPLOAD_KEYS.map((key) => (
                      <FileRow
                        key={key}
                        label={LABELS[key]}
                        file={matchedFiles[key]}
                        onRemove={() => onRemoveFile(key)}
                      />
                    ))}
                    <FileRow
                      label={LABELS.category_translation}
                      file={matchedFiles.category_translation}
                      optional
                      onRemove={() => onRemoveFile("category_translation")}
                    />
                  </ul>

                  {error && (
                    <p className="mt-4 rounded-md border border-line bg-fog px-3 py-2 text-sm text-ink">
                      {error}
                    </p>
                  )}

                  <div className="mt-6 flex flex-col gap-2.5">
                    <button
                      onClick={onAnalyze}
                      disabled={!allRequiredPresent || isLoading}
                      className="w-full rounded-lg bg-ink px-4 py-3 text-sm font-medium text-on-ink transition-colors hover:bg-ink/90 disabled:cursor-not-allowed disabled:bg-paper disabled:text-ash"
                    >
                      {isLoading ? "Analyzing…" : hasResults ? "Re-run analysis" : "Analyze my data"}
                    </button>
                    <button
                      onClick={onTrySample}
                      disabled={isLoading}
                      className="w-full rounded-lg border border-line px-4 py-3 text-sm font-medium text-ink-soft transition-colors hover:border-ink/40 hover:bg-paper disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Try it with sample data instead
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
