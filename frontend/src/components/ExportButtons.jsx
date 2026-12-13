import React, { useState } from "react";
import { Download, FileText } from "lucide-react";
import { api, getStoredToken } from "../services/api";

export default function ExportButtons({
  moduleName,
  title,
  summaryMetrics = {},
  chartPoints = [],
  notes = [],
}) {
  const [exporting, setExporting] = useState("");
  const [error, setError] = useState("");

  async function handleExport(format) {
    setExporting(format);
    setError("");
    try {
      const token = getStoredToken();
      if (!token && format === "csv") {
        // Allow public Dashboard CSV download even before login
        const lines = [
          `FinSight AI Report,${title}`,
          `Module,${moduleName}`,
          `Disclaimer,"Predictions are informational, not financial advice."`,
          "",
          "Metric,Value",
          ...Object.entries(summaryMetrics).map(([k, v]) => `"${k}","${v}"`),
        ];
        const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
        triggerBlobDownload(blob, `finsight_${moduleName.toLowerCase().replace(/\s+/g, "_")}.csv`);
        return;
      }

      const blob = await api.exportReport({
        module_name: moduleName,
        format,
        title,
        summary_metrics: summaryMetrics,
        chart_points: chartPoints,
        notes,
      });
      const ext = format === "pdf" ? "pdf" : "csv";
      triggerBlobDownload(
        blob,
        `finsight_${moduleName.toLowerCase().replace(/\s+/g, "_")}.${ext}`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting("");
    }
  }

  function triggerBlobDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onClick={() => handleExport("csv")}
        disabled={Boolean(exporting)}
        className="flex items-center gap-1.5 rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono text-[10px] uppercase tracking-wider text-slate-700 hover:border-bull/50 dark:border-indigo-500/30 dark:text-slate-200 disabled:opacity-50"
      >
        <Download className="h-3.5 w-3.5 text-bull" />
        {exporting === "csv" ? "Exporting..." : "Export CSV"}
      </button>

      <button
        type="button"
        onClick={() => handleExport("pdf")}
        disabled={Boolean(exporting)}
        className="flex items-center gap-1.5 rounded-lg border border-indigo-400/40 bg-indigo-500/10 px-2.5 py-1.5 font-mono text-[10px] uppercase tracking-wider text-indigo-700 hover:bg-indigo-500/20 dark:text-indigo-300 disabled:opacity-50"
      >
        <FileText className="h-3.5 w-3.5" />
        {exporting === "pdf" ? "Building PDF..." : "Export PDF"}
      </button>

      {error && <span className="font-mono text-[10px] text-bear">{error}</span>}
    </div>
  );
}
