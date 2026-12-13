import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";
import LiveIndexTicker from "../components/LiveIndexTicker";
import SentimentHub from "../components/SentimentHub";
import OverallHealthGauge from "../components/OverallHealthGauge";
import ExportButtons from "../components/ExportButtons";
import StockTile from "../components/StockTile";
import HubConnectorOverlay from "../components/HubConnectorOverlay";
import StockDetailDrawer from "../components/StockDetailDrawer";
import { MOCK_MARKET_SENTIMENT } from "../data/mockMarketSentiment";
import { api } from "../services/api";

// Lazy-load the heavy 60fps canvas animation bundle
const FlowingCurvesCanvas = lazy(() => import("../components/FlowingCurvesCanvas"));

const UNIVERSES = [
  { id: "nifty50", label: "Nifty 50" },
  { id: "nifty500", label: "Nifty 500" },
  { id: "crypto", label: "Crypto" },
];

export default function MarketDashboard({ darkMode }) {
  const [universe, setUniverse] = useState("nifty50");
  const [sentiment, setSentiment] = useState(() => MOCK_MARKET_SENTIMENT.nifty50);
  const [dataSourceMode, setDataSourceMode] = useState("mock");
  const [activeFilter, setActiveFilter] = useState("all");
  const [hoveredTicker, setHoveredTicker] = useState(null);
  const [selectedTile, setSelectedTile] = useState(null);
  const [refreshSeconds, setRefreshSeconds] = useState(30);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [healthScore, setHealthScore] = useState(null);

  const containerRef = useRef(null);
  const hubRef = useRef(null);
  const tileRefs = useRef({});

  const fetchSentiment = useCallback(async (targetUniverse) => {
    setIsRefreshing(true);
    try {
      const [liveData, healthData] = await Promise.all([
        api.getMarketSentiment(targetUniverse),
        api.getOverallHealthScore().catch(() => null),
      ]);
      setSentiment(liveData);
      if (healthData) setHealthScore(healthData);
      setDataSourceMode("fastapi");
    } catch {
      setSentiment(MOCK_MARKET_SENTIMENT[targetUniverse] || MOCK_MARKET_SENTIMENT.nifty50);
      setDataSourceMode("mock");
    } finally {
      setIsRefreshing(false);
      setRefreshSeconds(30);
    }
  }, []);

  useEffect(() => {
    setActiveFilter("all");
    fetchSentiment(universe);
  }, [universe, fetchSentiment]);

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const timer = window.setInterval(() => {
      setRefreshSeconds((prev) => {
        if (prev <= 1) {
          fetchSentiment(universe);
          return 30;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [universe, fetchSentiment]);

  const bullishTiles = useMemo(
    () => (sentiment.tiles || []).filter((t) => t.side === "bullish"),
    [sentiment.tiles]
  );
  const bearishTiles = useMemo(
    () => (sentiment.tiles || []).filter((t) => t.side === "bearish"),
    [sentiment.tiles]
  );

  const visibleBullish = activeFilter === "bearish" ? [] : bullishTiles;
  const visibleBearish = activeFilter === "bullish" ? [] : bearishTiles;
  const visibleAll = useMemo(
    () => [...visibleBullish, ...visibleBearish],
    [visibleBullish, visibleBearish]
  );

  return (
    <div className="space-y-4">
      {/* Top Bar: Live Index Ticker (Top Left) + Universe Toggle & 30s Auto-Refresh (Top Right) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <LiveIndexTicker indices={sentiment.indices} />

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center rounded-xl border border-slate-200 bg-white/80 p-1 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90">
            {UNIVERSES.map((u) => {
              const active = universe === u.id;
              return (
                <button
                  key={u.id}
                  type="button"
                  onClick={() => setUniverse(u.id)}
                  className={`rounded-lg px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider transition-all ${
                    active
                      ? "bg-slate-900 text-white dark:bg-indigo-500/25 dark:text-white dark:border dark:border-indigo-400/50"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                  }`}
                >
                  {u.label}
                </button>
              );
            })}
          </div>

          <button
            type="button"
            onClick={() => fetchSentiment(universe)}
            className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white/80 px-3 py-2 font-mono text-[11px] uppercase tracking-wider text-slate-600 hover:border-indigo-400/50 dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:text-indigo-200"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin text-bull" : ""}`} />
            <span>{refreshSeconds}s</span>
            <span className="hidden sm:inline text-[9px] text-slate-400">
              [{dataSourceMode === "fastapi" ? "API" : "MOCK"}]
            </span>
          </button>

          <ExportButtons
            moduleName="Market Sentiment"
            title={`FinSight AI Market Sentiment (${universe.toUpperCase()})`}
            summaryMetrics={{
              Universe: universe,
              Bullish: sentiment.bullish_count,
              Bearish: sentiment.bearish_count,
              OverallHealthScore: healthScore?.overall_score ?? "N/A",
            }}
            chartPoints={(sentiment.tiles || []).slice(0, 8).map((t) => ({
              label: t.ticker,
              value: t.change_pct,
            }))}
          />
        </div>
      </div>

      {/* Main Left-to-Right Terminal Canvas + Center Hub + Right Masonry Grid */}
      <div
        ref={containerRef}
        className="relative grid grid-cols-1 gap-6 rounded-2xl border border-slate-200/80 bg-white/60 p-4 backdrop-blur-md dark:border-indigo-500/20 dark:bg-[#060a10]/85 dark:shadow-neon-grid lg:grid-cols-12 lg:min-h-[600px] lg:p-6 terminal-grid-bg"
      >
        {/* SVG Bezier Curves from Hub to Tiles */}
        <HubConnectorOverlay
          containerRef={containerRef}
          hubRef={hubRef}
          tileRefs={tileRefs}
          tiles={visibleAll}
          hoveredTicker={hoveredTicker}
        />

        {/* LEFT: Lazy-loaded 60fps Flowing Curves Canvas */}
        <div className="relative order-2 hidden lg:order-1 lg:col-span-3 lg:block min-h-[460px] overflow-hidden rounded-xl border border-slate-200/50 dark:border-indigo-500/15 dark:bg-[#05080c]/70">
          <div className="pointer-events-none absolute left-3 top-3 z-10 font-mono text-[9px] uppercase tracking-[0.22em] text-slate-500 dark:text-indigo-300/70">
            Order-Flow Vectors // 60FPS
          </div>
          <Suspense
            fallback={
              <div className="flex h-full items-center justify-center font-mono text-xs text-slate-500">
                Initializing flow field...
              </div>
            }
          >
            <FlowingCurvesCanvas
              bullishTiles={bullishTiles}
              bearishTiles={bearishTiles}
              activeFilter={activeFilter}
              darkMode={darkMode}
            />
          </Suspense>
        </div>

        {/* CENTER: Tall Vertical Hub Bar + Overall Health Score Gauge */}
        <div className="relative z-10 order-1 flex flex-col sm:flex-row lg:flex-col xl:flex-row items-center justify-center gap-4 lg:order-2 lg:col-span-4">
          <SentimentHub
            bullishCount={sentiment.bullish_count}
            bearishCount={sentiment.bearish_count}
            markerValue={sentiment.hub_marker_value}
            bullishTiles={bullishTiles}
            bearishTiles={bearishTiles}
            activeFilter={activeFilter}
            onFilterSide={setActiveFilter}
            hubRef={hubRef}
          />
          <div className="w-full max-w-[210px]">
            <OverallHealthGauge healthScore={healthScore} />
          </div>
        </div>

        {/* RIGHT: Masonry-Style Grid of Stock Tiles (Green Top, Red Bottom) */}
        <div className="relative z-10 order-3 flex flex-col justify-between gap-5 lg:col-span-5 lg:overflow-visible max-h-[640px] overflow-y-auto lg:max-h-none pr-1">
          {visibleBullish.length > 0 && (
            <div>
              <div className="mb-2 flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-emerald-700 dark:text-bull">
                  Bullish Flow Leaders ({visibleBullish.length})
                </span>
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Click tile to inspect
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {visibleBullish.map((tile, idx) => (
                  <StockTile
                    key={tile.ticker}
                    tile={tile}
                    isHovered={hoveredTicker === tile.ticker}
                    onHover={setHoveredTicker}
                    onLeave={() => setHoveredTicker(null)}
                    onSelect={setSelectedTile}
                    tooltipPlacement={idx < 3 ? "bottom" : "top"}
                    tileRef={(el) => {
                      tileRefs.current[tile.ticker] = el;
                    }}
                  />
                ))}
              </div>
            </div>
          )}

          {visibleBearish.length > 0 && (
            <div>
              <div className="mb-2 flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-rose-700 dark:text-bear">
                  Bearish Distribution ({visibleBearish.length})
                </span>
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Order-flow profile
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {visibleBearish.map((tile) => (
                  <StockTile
                    key={tile.ticker}
                    tile={tile}
                    isHovered={hoveredTicker === tile.ticker}
                    onHover={setHoveredTicker}
                    onLeave={() => setHoveredTicker(null)}
                    onSelect={setSelectedTile}
                    tileRef={(el) => {
                      tileRefs.current[tile.ticker] = el;
                    }}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Click-to-open Stock Detail Drawer */}
      <StockDetailDrawer tile={selectedTile} onClose={() => setSelectedTile(null)} />
    </div>
  );
}
