import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Award, RefreshCw, TrendingDown, TrendingUp } from "lucide-react";
import {
  Area,
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../components/ErrorBanner";
import ExportButtons from "../components/ExportButtons";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

const TICKERS = [
  { value: "RELIANCE.NS", label: "RELIANCE.NS · Reliance Ind" },
  { value: "TCS.NS", label: "TCS.NS · Tata Consultancy" },
  { value: "INFY.NS", label: "INFY.NS · Infosys Ltd" },
];

const HORIZONS = [5, 10, 30];

export default function StocksTab() {
  const [symbol, setSymbol] = useState("RELIANCE.NS");
  const [days, setDays] = useState(5);
  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const fetchStockData = useCallback(async (targetSymbol, targetDays) => {
    setLoading(true);
    setError("");
    try {
      const [predResp, histResp] = await Promise.all([
        api.getStockPrediction(targetSymbol, targetDays),
        api.getStockHistory(targetSymbol, 60),
      ]);
      setPrediction(predResp);
      setHistory(histResp);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStockData(symbol, days);
  }, [symbol, days, fetchStockData]);

  // Merge historical indicators + forecast points with shaded CI range
  const combinedChartData = useMemo(() => {
    if (!prediction?.series) return [];
    const lastHistIdx = prediction.series.reduce(
      (acc, pt, idx) => (pt.kind === "historical" ? idx : acc),
      -1
    );

    return prediction.series.map((pt, idx) => {
      const isHist = pt.kind === "historical";
      const isBridge = idx === lastHistIdx;
      return {
        date: pt.date,
        historicalPrice: isHist ? pt.price : null,
        forecastPrice: !isHist || isBridge ? pt.price : null,
        sma20: pt.sma_20 ?? null,
        bbUpper: pt.bb_upper ?? null,
        bbLower: pt.bb_lower ?? null,
        ciBand:
          !isHist && pt.lower_bound != null && pt.upper_bound != null
            ? [pt.lower_bound, pt.upper_bound]
            : isBridge
            ? [pt.price, pt.price]
            : null,
      };
    });
  }, [prediction]);

  const indicatorSeries = useMemo(() => {
    return (history?.points || []).slice(-45);
  }, [history]);

  const positiveDelta = (prediction?.expected_change_pct || 0) >= 0;

  return (
    <div className="space-y-6">
      {/* Top Controls Bar */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
              PyTorch LSTM · GRU · Temporal Transformer
            </span>
            <h2 className="mt-0.5 text-lg font-bold tracking-tight">
              Quantitative Stock Forecast &amp; Technical Indicators
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Ticker Dropdown */}
            <select
              aria-label="Select ticker symbol"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-xs font-semibold dark:border-indigo-500/30 dark:bg-[#05080c] dark:text-white"
            >
              {TICKERS.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>

            {/* 5 / 10 / 30 Day Selector */}
            <div className="flex items-center rounded-xl border border-slate-200 bg-slate-100/80 p-1 dark:border-indigo-500/25 dark:bg-[#05080c]">
              {HORIZONS.map((d) => {
                const active = days === d;
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setDays(d)}
                    className={`rounded-lg px-3 py-1.5 font-mono text-xs font-semibold transition-all ${
                      active
                        ? "bg-slate-900 text-white dark:bg-bull/15 dark:text-bull dark:border dark:border-bull/40"
                        : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                    }`}
                  >
                    {d}D
                  </button>
                );
              })}
            </div>

            <button
              type="button"
              onClick={() => fetchStockData(symbol, days)}
              disabled={loading}
              className="flex items-center gap-1.5 rounded-xl border border-indigo-400/50 bg-indigo-600 px-3.5 py-2 font-mono text-xs font-semibold uppercase tracking-wider text-white hover:bg-indigo-500 disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              {loading ? "Forecasting" : "Run"}
            </button>

            {prediction && (
              <ExportButtons
                moduleName="Stock Prediction"
                title={`Stock Forecast - ${prediction.ticker} (${days}D)`}
                summaryMetrics={{
                  Ticker: prediction.ticker,
                  LatestClose: prediction.latest_close,
                  ProjectedEnd: prediction.predicted_end_price,
                  DeltaPct: `${prediction.expected_change_pct}%`,
                  BestModel: prediction.best_model || "Fallback",
                }}
                chartPoints={(prediction.series || [])
                  .filter((p) => p.kind === "forecast")
                  .map((p) => ({ label: p.date.slice(5), value: p.price }))}
                notes={
                  prediction.news_sentiment
                    ? [`News Sentiment (${prediction.news_sentiment.sentiment_source}): ${prediction.news_sentiment.average_score}`]
                    : []
                }
              />
            )}
          </div>
        </div>
        {error && (
          <div className="mt-3">
            <ErrorBanner message={error} onRetry={() => fetchStockData(symbol, days)} />
          </div>
        )}
      </div>

      {loading && <LoadingSkeleton rows={4} />}

      {prediction && !loading && (
        <>
          {/* KPI Summary Row */}
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-500">
                Latest Close ({prediction.ticker})
              </span>
              <p className="mt-1 font-mono text-2xl font-bold">
                ₹{prediction.latest_close.toLocaleString()}
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                Source: {prediction.data_source}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-500">
                {days}D Projected Close
              </span>
              <p
                className={`mt-1 flex items-center gap-1.5 font-mono text-2xl font-bold ${
                  positiveDelta ? "text-emerald-600 dark:text-bull" : "text-rose-600 dark:text-bear"
                }`}
              >
                {positiveDelta ? <TrendingUp className="h-5 w-5" /> : <TrendingDown className="h-5 w-5" />}
                ₹{prediction.predicted_end_price.toLocaleString()}
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                Expected Delta: {positiveDelta ? "+" : ""}
                {prediction.expected_change_pct}%
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-500">
                Auto-Selected Best Model
              </span>
              <p className="mt-1 flex items-center gap-1.5 font-mono text-xl font-bold text-indigo-600 dark:text-indigo-300">
                <Award className="h-5 w-5 text-bull" />
                {prediction.best_model || "Fallback"}
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                {prediction.model_status} · {prediction.confidence_method}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <span className="font-mono text-[10px] uppercase tracking-widest text-slate-500">
                Latest RSI(14) &amp; SMA(20)
              </span>
              <p className="mt-1 font-mono text-2xl font-bold">
                {prediction.indicators?.rsi_14?.toFixed(1) ?? "--"}
              </p>
              <p className="mt-1 font-mono text-[10px] text-slate-400">
                SMA-20: ₹{prediction.indicators?.sma_20?.toLocaleString() ?? "--"}
              </p>
            </div>
          </div>

          {/* Main Forecast Chart with Shaded Confidence Band + Bollinger + SMA20 */}
          <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                  {prediction.ticker} Price, Bollinger Bands &amp; {days}-Day Confidence Cone
                </h3>
                <p className="font-mono text-[10px] text-slate-400">
                  {prediction.disclaimer}
                </p>
              </div>
              <span className="font-mono text-[10px] uppercase text-bull">
                MC Dropout + Residual Std Band
              </span>
            </div>

            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={combinedChartData}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={24} />
                  <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} width={64} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="bbUpper"
                    name="BB Upper"
                    stroke="rgba(148,163,184,0.45)"
                    dot={false}
                    strokeDasharray="3 3"
                  />
                  <Line
                    type="monotone"
                    dataKey="bbLower"
                    name="BB Lower"
                    stroke="rgba(148,163,184,0.45)"
                    dot={false}
                    strokeDasharray="3 3"
                  />
                  <Line
                    type="monotone"
                    dataKey="sma20"
                    name="SMA 20"
                    stroke="#f59e0b"
                    dot={false}
                    strokeWidth={1.5}
                  />
                  <Area
                    type="monotone"
                    dataKey="ciBand"
                    name="95% Confidence Band"
                    stroke="none"
                    fill="#6366f1"
                    fillOpacity={0.25}
                  />
                  <Line
                    type="monotone"
                    dataKey="historicalPrice"
                    name="Historical Close"
                    stroke="#22ff88"
                    strokeWidth={2.2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecastPrice"
                    name="AI Forecast"
                    stroke="#818cf8"
                    strokeWidth={2.5}
                    strokeDasharray="5 4"
                    dot={{ r: 2.5 }}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* RSI(14) & MACD(12,26,9) Panels */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-5 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                RSI (14) Momentum Oscillator
              </h3>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={indicatorSeries}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={20} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} width={36} />
                    <Tooltip />
                    <ReferenceLine y={70} stroke="#ff2d55" strokeDasharray="4 4" />
                    <ReferenceLine y={30} stroke="#22ff88" strokeDasharray="4 4" />
                    <Line
                      type="monotone"
                      dataKey="rsi_14"
                      name="RSI 14"
                      stroke="#38bdf8"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-5 dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                MACD (12, 26, 9) Trend Convergence
              </h3>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={indicatorSeries}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={20} />
                    <YAxis tick={{ fontSize: 10 }} width={42} />
                    <Tooltip />
                    <ReferenceLine y={0} stroke="rgba(148,163,184,0.4)" />
                    <Bar dataKey="macd_hist" name="Histogram">
                      {indicatorSeries.map((pt) => (
                        <Cell
                          key={pt.date}
                          fill={pt.macd_hist >= 0 ? "#22ff88" : "#ff2d55"}
                        />
                      ))}
                    </Bar>
                    <Line
                      type="monotone"
                      dataKey="macd"
                      name="MACD"
                      stroke="#818cf8"
                      strokeWidth={1.8}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="macd_signal"
                      name="Signal"
                      stroke="#f59e0b"
                      strokeWidth={1.6}
                      dot={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Backtest Model Comparison Card */}
          <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-bull">
                  Chronological 80/20 Walk-Forward Backtest
                </span>
                <h3 className="text-base font-bold">
                  Architecture Comparison ({prediction.ticker})
                </h3>
              </div>
              <span className="font-mono text-[11px] text-slate-400">
                {prediction.disclaimer}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              {Object.entries(prediction.backtest_metrics || {}).map(([arch, metrics]) => {
                const isBest = arch === prediction.best_model;
                return (
                  <div
                    key={arch}
                    className={`rounded-xl border p-4 transition-all ${
                      isBest
                        ? "border-bull/60 bg-bull/10 shadow-neon-bull"
                        : "border-slate-200/80 bg-slate-50/70 dark:border-indigo-500/20 dark:bg-[#05080c]/70"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-bold">{arch}</span>
                      {isBest && (
                        <span className="rounded-full bg-bull/20 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-emerald-700 dark:text-bull">
                          BEST MODEL
                        </span>
                      )}
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                      <div>
                        <span className="block text-[9px] uppercase text-slate-400">RMSE</span>
                        <span className="font-bold">{metrics.rmse.toFixed(2)}</span>
                      </div>
                      <div>
                        <span className="block text-[9px] uppercase text-slate-400">MAPE</span>
                        <span className="font-bold">{metrics.mape.toFixed(2)}%</span>
                      </div>
                      <div>
                        <span className="block text-[9px] uppercase text-slate-400">Dir Acc</span>
                        <span className="font-bold">{metrics.directional_accuracy.toFixed(1)}%</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Optional FinBERT News Sentiment Panel */}
          {prediction.news_sentiment && (
            <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
                    Optional News Sentiment · {prediction.news_sentiment.sentiment_source} (
                    {prediction.news_sentiment.headline_source})
                  </span>
                  <h3 className="text-base font-bold">
                    Headline Sentiment ({prediction.ticker})
                  </h3>
                </div>

                <div className="flex items-center gap-2.5 font-mono">
                  <span className="text-sm font-bold">
                    Avg:{" "}
                    {prediction.news_sentiment.average_score >= 0 ? "+" : ""}
                    {prediction.news_sentiment.average_score.toFixed(3)}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                      prediction.news_sentiment.label === "bullish"
                        ? "bg-bull/15 text-emerald-700 dark:text-bull"
                        : prediction.news_sentiment.label === "bearish"
                        ? "bg-bear/15 text-rose-700 dark:text-bear"
                        : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                    }`}
                  >
                    {prediction.news_sentiment.label}
                  </span>
                </div>
              </div>

              <div className="grid gap-2 sm:grid-cols-2">
                {(prediction.news_sentiment.headlines || []).map((item, idx) => (
                  <div
                    key={idx}
                    className="flex items-start justify-between gap-3 rounded-lg border border-slate-200/70 bg-slate-50/70 px-3 py-2 font-mono text-xs dark:border-indigo-500/15 dark:bg-[#05080c]/70"
                  >
                    <span className="text-slate-700 dark:text-slate-200">{item.title}</span>
                    <span
                      className={`shrink-0 font-bold ${
                        item.score >= 0.15
                          ? "text-emerald-600 dark:text-bull"
                          : item.score <= -0.15
                          ? "text-rose-600 dark:text-bear"
                          : "text-slate-400"
                      }`}
                    >
                      {item.score >= 0 ? "+" : ""}
                      {item.score.toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
