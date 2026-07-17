"use client";

import { useRef, useState } from "react";
import Hero from "@/components/Hero";
import RevenueTrendChart from "@/components/RevenueTrendChart";
import KpiRow from "@/components/KpiRow";
import ProductPerformanceTable from "@/components/ProductPerformanceTable";
import CustomerSegments from "@/components/CustomerSegments";
import ExecutiveSummary from "@/components/ExecutiveSummary";
import ExportSection from "@/components/ExportSection";
import { analyzeSampleData, analyzeUploadedFiles, downloadPdfReport } from "@/lib/api";
import { AnalysisPayload, UploadKey, matchUploadKey } from "@/lib/types";

// Same flag Hero.tsx reads — kept in sync so the export behavior matches
// what the UI is promising: demo builds preview the PDF instead of forcing
// a download onto a stranger's machine.
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

export default function Page() {
  const [matchedFiles, setMatchedFiles] = useState<Partial<Record<UploadKey, File>>>({});
  const [results, setResults] = useState<AnalysisPayload | null>(null);
  const [usedSample, setUsedSample] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  function handleFilesAdded(files: File[]) {
    setMatchedFiles((prev) => {
      const next = { ...prev };
      for (const file of files) {
        const key = matchUploadKey(file.name);
        if (key) next[key] = file;
      }
      return next;
    });
    setError(null);
  }

  function handleRemoveFile(key: UploadKey) {
    setMatchedFiles((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }

  async function runAnalysis(fn: () => Promise<AnalysisPayload>, sample: boolean) {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await fn();
      setResults(payload);
      setUsedSample(sample);
      requestAnimationFrame(() => {
        resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    } catch (e: any) {
      setError(e?.message || "Something went wrong while analyzing the data.");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleExport() {
    setIsExporting(true);
    setError(null);
    try {
      await downloadPdfReport(usedSample ? null : matchedFiles, usedSample, DEMO_MODE);
    } catch (e: any) {
      setError(e?.message || "Something went wrong while building the PDF.");
    } finally {
      setIsExporting(false);
    }
  }

  return (
    <main>
      <Hero
        matchedFiles={matchedFiles}
        onFilesAdded={handleFilesAdded}
        onRemoveFile={handleRemoveFile}
        onAnalyze={() => runAnalysis(() => analyzeUploadedFiles(matchedFiles), false)}
        onTrySample={() => runAnalysis(analyzeSampleData, true)}
        isLoading={isLoading}
        error={error}
        hasResults={!!results}
      />

      <div ref={resultsRef}>
        {results && (
          <>
            <RevenueTrendChart monthly={results.revenue_trend.monthly} summary={results.revenue_trend.summary} />
            <KpiRow kpis={results.kpis} />
            <ProductPerformanceTable productPerformance={results.product_performance} />
            <CustomerSegments segments={results.customer_segments} />
            <ExecutiveSummary
              summaryText={results.executive_summary}
              recommendations={results.recommendations}
              dataNotes={results.meta.data_notes}
              meta={results.meta}
            />
            <ExportSection onExport={handleExport} isExporting={isExporting} />
          </>
        )}
      </div>

      <footer className="flex items-center justify-center gap-2 bg-paper px-4 py-8 text-center text-xs text-slate">
        <img src="/vaelith-logo.svg" alt="" className="h-4 w-4 opacity-70" />
        Vaelith · Engineering Clarity from Complexity.
      </footer>
    </main>
  );
}
