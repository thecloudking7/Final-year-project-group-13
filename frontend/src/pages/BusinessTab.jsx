import React, { useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Lightbulb,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../components/ErrorBanner";
import ExportButtons from "../components/ExportButtons";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

function AnomalyHighlightDot(props) {
  const { cx, cy, payload } = props;
  if (cx == null || cy == null || !payload?.is_anomaly) return null;
  return (
    <circle
      cx={cx}
      cy={cy}
      r={6}
      fill="#ff2d55"
      stroke="#ffffff"
      strokeWidth={2}
    />
  );
}

export default function BusinessTab() {
  const fileInputRef = useRef(null);
  const [companyName, setCompanyName] = useState("FinSight Demo Corp");
  const [dragActive, setDragActive] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function processFile(file) {
    if (!file) return;
    setSelectedFileName(file.name);
    setLoading(true);
    setError("");
    try {
      const data = await api.uploadBusinessFinancials(file, companyName);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDownloadSample() {
    setError("");
    try {
      const csvText = await api.fetchBusinessSampleCsv();
      const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "finsight_sample_financials.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAnalyzeSample() {
    setError("");
    setLoading(true);
    try {
      const csvText = await api.fetchBusinessSampleCsv();
      const sampleFile = new File([csvText], "finsight_sample_financials.csv", {
        type: "text/csv",
      });
      setSelectedFileName(sampleFile.name);
      const data = await api.uploadBusinessFinancials(sampleFile, companyName);
      setResult(data);
    } catch (err) {
      setError(err.message);
      setLoading(false);
    } finally {
      setLoading(false);
    }
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) processFile(file);
  }

  const chartData = useMemo(() => {
    if (!result?.timeline) return [];
    const lastActualIdx = result.timeline.reduce(
      (acc, pt, idx) => (pt.kind === "actual" ? idx : acc),
      -1
    );

    return result.timeline.map((pt, idx) => {
      const isActual = pt.kind === "actual";
      const isBridge = idx === lastActualIdx;
      return {
        date: pt.date,
        actualRevenue: isActual ? pt.revenue : null,
        forecastRevenue: !isActual || isBridge ? pt.revenue : null,
        actualProfit: isActual ? pt.profit : null,
        forecastProfit: !isActual || isBridge ? pt.profit : null,
        revenueBand:
          !isActual && pt.revenue_lower != null && pt.revenue_upper != null
            ? [pt.revenue_lower, pt.revenue_upper]
            : isBridge
            ? [pt.revenue, pt.revenue]
            : null,
        is_anomaly: pt.is_anomaly,
      };
    });
  }, [result]);

  return (
    <div className="space-y-6">
      {/* Drag-and-Drop Financial Statement Uploader */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
              CSV / Excel KPI Engine · Prophet / ARIMA · Isolation Forest
            </span>
            <h2 className="mt-0.5 text-lg font-bold tracking-tight">
              Business Performance &amp; Financial Health Analyzer
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleDownloadSample}
              className="flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider hover:border-indigo-400 dark:border-indigo-500/30"
            >
              <Download className="h-3.5 w-3.5" />
              Download Sample CSV
            </button>
            <button
              type="button"
              onClick={handleAnalyzeSample}
              disabled={loading}
              className="flex items-center gap-1.5 rounded-lg border border-bull/50 bg-bull/15 px-3 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-700 hover:bg-bull/25 dark:text-bull disabled:opacity-60"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {loading ? "Analyzing..." : "Analyze Sample CSV"}
            </button>
          </div>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Company / Entity Name
            </label>
            <input
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
            <p className="mt-2 font-mono text-[10px] text-slate-400">
              Required columns: date, revenue, cost, profit, cash_flow, assets, liabilities, current_assets, current_liabilities.
            </p>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
            }}
            className={`sm:col-span-2 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-5 text-center transition-all ${
              dragActive
                ? "border-bull bg-bull/10"
                : "border-slate-300 hover:border-indigo-400 dark:border-indigo-500/35 dark:bg-[#05080c]/60"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx,.xls"
              className="hidden"
              onChange={(e) => processFile(e.target.files?.[0])}
            />
            <UploadCloud className="h-7 w-7 text-indigo-400" />
            <p className="mt-2 font-mono text-xs font-semibold">
              {selectedFileName ? (
                <span className="inline-flex items-center gap-1.5 text-bull">
                  <FileSpreadsheet className="h-4 w-4" /> {selectedFileName}
                </span>
              ) : (
                "Drag & drop CSV or Excel financials here, or click to browse"
              )}
            </p>
            <p className="mt-1 font-mono text-[10px] text-slate-400">
              Auto-detects column aliases · Generates 6-period forecast &amp; anomaly flags
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-3">
            <ErrorBanner message={error} />
          </div>
        )}
      </div>

      {loading && <LoadingSkeleton rows={4} />}

      {result && !loading && (
        <>
          <div className="flex justify-end">
            <ExportButtons
              moduleName="Business Performance"
              title={`Business Financial Report - ${result.company_name}`}
              summaryMetrics={{
                HealthScore: result.financial_health_score,
                TotalRevenue: result.kpis.total_revenue,
                NetMarginPct: result.kpis.net_margin_pct,
                CurrentRatio: result.kpis.current_ratio,
                Anomalies: result.anomalies.length,
              }}
              chartPoints={(result.forecast || []).map((f) => ({
                label: f.date.slice(0, 7),
                value: f.revenue,
              }))}
              notes={result.insights.map((ins) => `${ins.title}: ${ins.detail}`)}
            />
          </div>
          {/* Health Score + KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-bull/40 bg-bull/10 p-4 shadow-neon-bull">
              <span className="font-mono text-[10px] uppercase tracking-widest text-emerald-700 dark:text-bull">
                Financial Health Score
              </span>
              <p className="mt-1 font-mono text-3xl font-bold text-emerald-600 dark:text-bull dark:glow-bull">
                {result.financial_health_score.toFixed(1)} / 100
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-500 dark:text-slate-300">
                {result.periods_analyzed} periods · {result.forecast_method}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-400">
                Revenue Growth (MoM / YoY)
              </span>
              <p className="mt-1 font-mono text-xl font-bold">
                {result.kpis.revenue_growth_mom_pct >= 0 ? "+" : ""}
                {result.kpis.revenue_growth_mom_pct}% /{" "}
                {result.kpis.revenue_growth_yoy_pct >= 0 ? "+" : ""}
                {result.kpis.revenue_growth_yoy_pct}%
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                Total Rev: ${result.kpis.total_revenue.toLocaleString()}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-400">
                Gross / Net Margin &amp; ROI
              </span>
              <p className="mt-1 font-mono text-xl font-bold text-indigo-500 dark:text-indigo-300">
                {result.kpis.gross_margin_pct}% / {result.kpis.net_margin_pct}%
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                Annualized ROI: {result.kpis.roi_pct}%
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-400">
                Current Ratio · Debt/Asset
              </span>
              <p className="mt-1 font-mono text-xl font-bold">
                {result.kpis.current_ratio}x · {result.kpis.debt_to_asset_ratio}
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                Cash Flow: {result.kpis.cash_flow_trend.toUpperCase()} ($
                {result.kpis.cash_flow_latest.toLocaleString()})
              </p>
            </div>
          </div>

          {/* Revenue & Profit Chart with Forecast Confidence Band + Anomaly Dots */}
          <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                  {result.company_name} — Revenue &amp; Profit with 6-Period Forecast Band
                </h3>
                <p className="font-mono text-[10px] text-slate-400">
                  Red markers highlight anomalous periods flagged by Isolation Forest &amp; Z-score ·{" "}
                  {result.disclaimer}
                </p>
              </div>
              <span className="rounded-full border border-bear/40 bg-bear/10 px-2.5 py-0.5 font-mono text-[10px] font-bold text-rose-700 dark:text-bear">
                {result.anomalies.length} Anomal{result.anomalies.length === 1 ? "y" : "ies"} Flagged
              </span>
            </div>

            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={16} />
                  <YAxis tick={{ fontSize: 10 }} width={64} />
                  <Tooltip />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="revenueBand"
                    name="Revenue Forecast Interval"
                    stroke="none"
                    fill="#6366f1"
                    fillOpacity={0.22}
                  />
                  <Line
                    type="monotone"
                    dataKey="actualRevenue"
                    name="Revenue (Actual)"
                    stroke="#38bdf8"
                    strokeWidth={2.2}
                    dot={<AnomalyHighlightDot />}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecastRevenue"
                    name="Revenue (Forecast)"
                    stroke="#818cf8"
                    strokeWidth={2.2}
                    strokeDasharray="5 4"
                    dot={{ r: 2 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="actualProfit"
                    name="Profit (Actual)"
                    stroke="#22ff88"
                    strokeWidth={2}
                    dot={<AnomalyHighlightDot />}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecastProfit"
                    name="Profit (Forecast)"
                    stroke="#10b981"
                    strokeWidth={2}
                    strokeDasharray="5 4"
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Plain-English Insights & Flagged Anomalies */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 lg:col-span-7">
              <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                Executive Insights (LLM-Ready Structure)
              </h3>
              <div className="space-y-3">
                {result.insights.map((ins, idx) => {
                  const Icon =
                    ins.category === "strength"
                      ? CheckCircle2
                      : ins.category === "risk"
                      ? AlertTriangle
                      : Lightbulb;
                  const tone =
                    ins.category === "strength"
                      ? "border-bull/30 bg-bull/10 text-emerald-800 dark:text-emerald-200"
                      : ins.category === "risk"
                      ? "border-bear/35 bg-bear/10 text-rose-800 dark:text-rose-200"
                      : "border-indigo-400/35 bg-indigo-500/10 text-indigo-900 dark:text-indigo-200";
                  return (
                    <div key={idx} className={`flex items-start gap-3 rounded-xl border p-3.5 ${tone}`}>
                      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
                      <div>
                        <div className="font-mono text-xs font-bold uppercase tracking-wider">
                          [{ins.category}] {ins.title}
                        </div>
                        <p className="mt-1 text-xs opacity-90">{ins.detail}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 lg:col-span-5">
              <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-rose-600 dark:text-bear">
                Detected Anomalous Periods
              </h3>
              {result.anomalies.length === 0 ? (
                <p className="font-mono text-xs text-slate-400">
                  No anomalous financial periods detected.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {result.anomalies.map((anom) => (
                    <div
                      key={anom.date}
                      className="rounded-xl border border-bear/30 bg-bear/10 p-3 font-mono text-xs"
                    >
                      <div className="flex items-center justify-between font-bold text-rose-700 dark:text-bear">
                        <span>{anom.date}</span>
                        <span>Rev ${anom.revenue.toLocaleString()}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-300">
                        Cost ${anom.cost.toLocaleString()} · Cash Flow ${anom.cash_flow.toLocaleString()}
                      </p>
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {anom.reasons.map((r) => (
                          <span
                            key={r}
                            className="rounded border border-bear/30 px-1.5 py-0.5 text-[9px] uppercase text-rose-700 dark:text-rose-200"
                          >
                            {r}
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
              <p className="mt-4 font-mono text-[10px] text-slate-400">
                {result.disclaimer}
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
