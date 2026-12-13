import React, { useEffect, useRef } from "react";

/**
 * 60fps HTML5 Canvas rendering animated bullish (upward green) and bearish (downward red)
 * curves flowing into the center sentiment hub, with subtle mouse-move parallax and bloom.
 */
export default function FlowingCurvesCanvas({
  bullishTiles = [],
  bearishTiles = [],
  activeFilter = "all",
  darkMode = true,
}) {
  const canvasRef = useRef(null);
  const pointerRef = useRef({ x: 0, y: 0, targetX: 0, targetY: 0 });

  useEffect(() => {
    const handleMouseMove = (e) => {
      const nx = (e.clientX / window.innerWidth - 0.5) * 2;
      const ny = (e.clientY / window.innerHeight - 0.5) * 2;
      pointerRef.current.targetX = nx * 18;
      pointerRef.current.targetY = ny * 14;
    };
    window.addEventListener("mousemove", handleMouseMove, { passive: true });
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext("2d");
    if (!ctx) return undefined;

    let rafId = 0;
    let width = 0;
    let height = 0;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = rect.width;
      height = rect.height;
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener("resize", resize);

    const bullCount = Math.max(bullishTiles.length, 6);
    const bearCount = Math.max(bearishTiles.length, 6);

    const render = (timeMs) => {
      const t = timeMs * 0.001;
      const ptr = pointerRef.current;
      ptr.x += (ptr.targetX - ptr.x) * 0.08;
      ptr.y += (ptr.targetY - ptr.y) * 0.08;

      ctx.clearRect(0, 0, width, height);

      // Subtle horizontal blue/purple telemetry grid accents
      ctx.save();
      ctx.strokeStyle = darkMode
        ? "rgba(99, 102, 241, 0.14)"
        : "rgba(99, 102, 241, 0.12)";
      ctx.lineWidth = 1;
      const rows = 10;
      for (let r = 1; r < rows; r += 1) {
        const y = (height / rows) * r + ptr.y * 0.25;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }
      ctx.restore();

      const drawStream = (count, isBull) => {
        const dimmed =
          (isBull && activeFilter === "bearish") ||
          (!isBull && activeFilter === "bullish");

        const baseColor = isBull ? "34, 255, 136" : "255, 45, 85";
        const hubCenterY = isBull ? height * 0.27 : height * 0.73;

        for (let i = 0; i < count; i += 1) {
          const ratio = count > 1 ? i / (count - 1) : 0.5;
          const startY = isBull
            ? height * (0.58 + ratio * 0.36)
            : height * (0.06 + ratio * 0.36);

          const endY = hubCenterY + (ratio - 0.5) * (height * 0.32);
          const wave = Math.sin(t * 1.4 + i * 0.85) * 14;
          const parallaxShiftY = ptr.y * (0.5 + ratio * 0.6);
          const parallaxShiftX = ptr.x * (0.4 + ratio * 0.5);

          const cp1x = width * 0.34 + parallaxShiftX;
          const cp1y = startY + (isBull ? -36 : 36) + wave + parallaxShiftY;
          const cp2x = width * 0.72 + parallaxShiftX * 0.5;
          const cp2y = endY + wave * 0.5 + parallaxShiftY * 0.5;

          ctx.save();
          ctx.beginPath();
          ctx.moveTo(-10, startY + parallaxShiftY);
          ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, width + 4, endY);

          ctx.strokeStyle = `rgba(${baseColor}, ${dimmed ? 0.12 : 0.42 + (i % 3) * 0.15})`;
          ctx.lineWidth = dimmed ? 1 : 1.5 + (i % 3) * 0.45;
          ctx.shadowColor = `rgba(${baseColor}, ${dimmed ? 0.1 : 0.85})`;
          ctx.shadowBlur = dimmed ? 0 : 12;
          ctx.stroke();

          // Travelling energy pulse particle along the curve
          if (!dimmed) {
            const p = (t * (0.28 + (i % 4) * 0.06) + ratio) % 1;
            const inv = 1 - p;
            const px =
              inv * inv * inv * -10 +
              3 * inv * inv * p * cp1x +
              3 * inv * p * p * cp2x +
              p * p * p * (width + 4);
            const py =
              inv * inv * inv * (startY + parallaxShiftY) +
              3 * inv * inv * p * cp1y +
              3 * inv * p * p * cp2y +
              p * p * p * endY;

            ctx.beginPath();
            ctx.arc(px, py, 2.3, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(${baseColor}, 0.95)`;
            ctx.shadowBlur = 14;
            ctx.fill();
          }
          ctx.restore();
        }
      };

      drawStream(bullCount, true);
      drawStream(bearCount, false);

      rafId = window.requestAnimationFrame(render);
    };

    rafId = window.requestAnimationFrame(render);
    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  }, [bullishTiles.length, bearishTiles.length, activeFilter, darkMode]);

  return (
    <canvas
      ref={canvasRef}
      aria-label="Animated market sentiment flow curves"
      className="h-full w-full block"
    />
  );
}
