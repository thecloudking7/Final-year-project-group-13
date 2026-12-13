import React, { useCallback, useEffect, useState } from "react";
import { BrainCircuit } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../components/ErrorBanner";
import ExportButtons from "../components/ExportButtons";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

function ExplainabilityCard({ modelData, barColor }) {
  if (!modelData) return null;

  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
            {modelData.module} · {modelData.dataset_source}
          </span>
          <h3 className="mt-0.5 text-lg font-bold">{modelData.model_name}</h3>
        </div>

        <ExportButtons
          moduleName={modelData.module}
          title={`${modelData.module} Global SHAP Explainability`}
          summaryMetrics={modelData.metrics}
          chartPoints={modelData.features.map((f) => ({
            label: f.feature,
            value: f.importance_pct,
          }))}
          notes={[modelData.plain_english_overview]}
        />
      </div>

      <p className="rounded-xl border border-slate-200/70 bg-slate-50/70 p-3.5 text-xs leading-relaxed text-slate-700 dark:border-indigo-500/20 dark:bg-[#05080c]/70 dark:text-slate-300">
        {modelData.plain_english_overview}
      </p>

      {/* Evaluation Metrics */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {Object.entries(modelData.metrics || {}).map(([k, v]) => (
          <div
            key={k}
            className="rounded-lg border border-slate-200/70 p-2.5 font-mono dark:border-indigo-500/20 dark:bg-[#05080c]/60"
          >
            <span className="block text-[9px] uppercase text-slate-400">{k}</span>
            <span className="text-sm font-bold">{Number(v).toFixed(4)}</span>
          </div>
        ))}
      </div>

      {/* SHAP Feature Importance Bar Chart */}
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={modelData.features} layout="vertical" margin={{ left: 24 }}>
            <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
            <XAxis type="number" unit="%" tick={{ fontSize: 10 }} />
            <YAxis dataKey="feature" type="category" width={115} tick={{ fontSize: 10 }} />
            <Tooltip />
            <Bar dataKey="importance_pct" name="Importance %" radius={[4, 4, 4, 4]}>
              {modelData.features.map((item) => (
                <Cell key={item.feature} fill={barColor} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Plain-English Feature Breakdown */}
      <div className="space-y-2 border-t border-slate-200/70 pt-3 dark:border-indigo-500/20">
        {modelData.features.map((feat) => (
          <div key={feat.feature} className="text-xs">
            <span className="font-mono font-bold text-indigo-500 dark:text-bull">
              {feat.feature} ({feat.importance_pct}% · |SHAP| {feat.mean_abs_shap}):
            </span>{" "}
            <span className="text-slate-600 dark:text-slate-300">{feat.plain_english}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ExplainabilityTab() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const resp = await api.getExplainabilitySummary();
      setData(resp);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  if (loading) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorBanner message={error} onRetry={loadSummary} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-400/40 bg-indigo-500/15 text-indigo-400">
            <BrainCircuit className="h-5 w-5" />
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
              Global SHAP TreeExplainer Attribution
            </span>
            <h2 className="text-lg font-bold">Model Transparency &amp; Explainability</h2>
          </div>
        </div>
        <span className="font-mono text-[11px] text-slate-400">{data?.disclaimer}</span>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <ExplainabilityCard modelData={data?.fraud_model} barColor="#ff2d55" />
        <ExplainabilityCard modelData={data?.credit_risk_model} barColor="#22ff88" />
      </div>
    </div>
  );
}
