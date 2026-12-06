/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        bg: {
          base:    "#050b18",
          surface: "#0d1526",
          card:    "#111d35",
          hover:   "#162040",
        },
        border: {
          DEFAULT: "#1e2d4a",
          bright:  "#2a3f66",
        },
        accent: {
          DEFAULT: "#6366f1",
          light:   "#818cf8",
          glow:    "rgba(99,102,241,0.25)",
        },
        cyan: {
          DEFAULT: "#22d3ee",
          glow:    "rgba(34,211,238,0.2)",
        },
        traffic: {
          normal:  "#22c55e",
          slow:    "#f59e0b",
          jam:     "#ef4444",
          unknown: "#94a3b8",
        },
      },
      boxShadow: {
        card:   "0 4px 24px rgba(0,0,0,0.4)",
        glow:   "0 0 20px rgba(99,102,241,0.35)",
        "glow-cyan": "0 0 20px rgba(34,211,238,0.25)",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4,0,0.6,1) infinite",
        "fade-in":    "fadeIn 0.4s ease-out",
        "slide-up":   "slideUp 0.4s ease-out",
      },
      keyframes: {
        fadeIn:  { "0%": { opacity: "0" }, "100%": { opacity: "1" } },
        slideUp: { "0%": { opacity: "0", transform: "translateY(16px)" }, "100%": { opacity: "1", transform: "translateY(0)" } },
      },
    },
  },
  plugins: [],
};
