import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: "#050505", surface: "#0A0A0A", raised: "#181818" },
        line: { DEFAULT: "#1C1C1C", strong: "#2C2C2C" },
        ink: { DEFAULT: "#ECEBE7", muted: "#B9B8B2", dim: "#7A7A75" },
        accent: { DEFAULT: "#1BA6CD", weak: "#092229" },
        ok: "#22C55E",
        warn: "#F59E0B",
        bad: "#BA1616",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["var(--font-geist-mono)", "ui-monospace", "Menlo", "monospace"],
      },
      fontSize: {
        xxs: ["0.6875rem", { lineHeight: "1rem" }],
        xs: ["0.75rem", { lineHeight: "1rem" }],
        sm: ["0.8125rem", { lineHeight: "1.25rem" }],
        base: ["0.875rem", { lineHeight: "1.375rem" }],
        lg: ["0.9375rem", { lineHeight: "1.5rem" }],
        xl: ["1.125rem", { lineHeight: "1.625rem" }],
        "2xl": ["1.25rem", { lineHeight: "1.75rem" }],
        "3xl": ["1.5rem", { lineHeight: "2rem" }],
      },
      borderRadius: { sm: "2px", DEFAULT: "3px", md: "4px", lg: "4px" },
      boxShadow: { pop: "0 30px 80px -20px rgba(0,0,0,0.75)" },
    },
  },
  plugins: [],
};

export default config;
