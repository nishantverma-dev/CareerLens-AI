/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060A1A",
          900: "#0A0F24",
          850: "#0D1330",
          800: "#111833",
          700: "#1A2447",
          600: "#26325F",
          500: "#3A4878",
        },
        brand: { violet: "#7C5CFF", blue: "#3B82F6", cyan: "#22D3EE" },
        ok: "#34D399",
        warn: "#FBBF24",
        bad: "#FB7185",
      },
      fontFamily: {
        display: ["Sora", "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ["Manrope", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(124,92,255,0.25), 0 10px 40px -12px rgba(124,92,255,0.45)",
      },
      keyframes: {
        rise: { from: { opacity: "0", transform: "translateY(8px)" }, to: { opacity: "1", transform: "translateY(0)" } },
        pulseRing: { "0%,100%": { opacity: "0.5" }, "50%": { opacity: "1" } },
      },
      animation: { rise: "rise 0.35s ease-out both", pulseRing: "pulseRing 1.6s ease-in-out infinite" },
    },
  },
  plugins: [],
};
