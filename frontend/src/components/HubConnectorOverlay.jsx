import React, { useEffect, useState } from "react";

/**
 * Computes thin glowing SVG Bezier curves connecting the center SentimentHub
 * to each visible stock tile in the right-hand masonry grid.
 */
export default function HubConnectorOverlay({
  containerRef,
  hubRef,
  tileRefs,
  tiles,
  hoveredTicker,
}) {
  const [paths, setPaths] = useState([]);

  useEffect(() => {
    const computePaths = () => {
      const container = containerRef.current;
      const hub = hubRef.current;
      if (!container || !hub) return;

      const cRect = container.getBoundingClientRect();
      const hRect = hub.getBoundingClientRect();
      const startX = hRect.right - cRect.left;

      const nextPaths = [];
      tiles.forEach((tile) => {
        const el = tileRefs.current[tile.ticker];
        if (!el) return;
        const tRect = el.getBoundingClientRect();
        const endX = tRect.left - cRect.left;
        const endY = tRect.top - cRect.top + tRect.height * 0.5;
        const startY =
          tile.side === "bullish"
            ? hRect.top - cRect.top + hRect.height * 0.25
            : hRect.top - cRect.top + hRect.height * 0.75;

        if (endX <= startX + 4) return;
        const midX = startX + (endX - startX) * 0.52;
        const d = `M ${startX.toFixed(1)} ${startY.toFixed(1)} C ${midX.toFixed(1)} ${startY.toFixed(1)}, ${midX.toFixed(1)} ${endY.toFixed(1)}, ${endX.toFixed(1)} ${endY.toFixed(1)}`;
        nextPaths.push({ ticker: tile.ticker, side: tile.side, d });
      });

      setPaths(nextPaths);
    };

    const raf = requestAnimationFrame(computePaths);
    window.addEventListener("resize", computePaths);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", computePaths);
    };
  }, [containerRef, hubRef, tileRefs, tiles]);

  if (!paths.length) return null;

  return (
    <svg
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 hidden h-full w-full lg:block overflow-visible z-0"
    >
      <defs>
        <filter id="connector-glow">
          <feGaussianBlur stdDeviation="2.2" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      {paths.map((item) => {
        const active = hoveredTicker === item.ticker;
        const stroke = item.side === "bullish" ? "#22ff88" : "#ff2d55";
        return (
          <path
            key={item.ticker}
            d={item.d}
            fill="none"
            stroke={stroke}
            strokeWidth={active ? 2.2 : 1}
            strokeOpacity={active ? 0.95 : hoveredTicker ? 0.14 : 0.34}
            filter={active ? "url(#connector-glow)" : undefined}
            className="transition-all duration-200"
          />
        );
      })}
    </svg>
  );
}
