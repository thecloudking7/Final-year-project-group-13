/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Space Grotesk"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        terminal: "#05080c",
        bull: "#22ff88",
        bear: "#ff2d55",
        brand: {
          50: "#eef2ff",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca",
        },
      },
      boxShadow: {
        "neon-bull": "0 0 18px rgba(34, 255, 136, 0.35)",
        "neon-bear": "0 0 18px rgba(255, 45, 85, 0.35)",
        "neon-grid": "0 0 24px rgba(99, 102, 241, 0.18)",
      },
    },
  },
  plugins: [],
};
