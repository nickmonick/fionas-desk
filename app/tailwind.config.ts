import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: "#F7F4EE", surface: "#FDFBF7", raised: "#EFE9DF" },
        line: { DEFAULT: "#E4DED3", strong: "#CFC7B9" },
        ink: { DEFAULT: "#1F1B16", muted: "#5E554A", dim: "#7B7266" },
        accent: { DEFAULT: "#1D3F8F", weak: "#E3E8F4" },
        ok: "#16803C",
        warn: "#B45309",
        bad: "#B91C1C",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        serif: ["var(--font-serif)", "ui-serif", "Georgia", "serif"],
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
      borderRadius: { sm: "4px", DEFAULT: "6px", md: "8px", lg: "12px" },
      boxShadow: { pop: "0 8px 24px rgba(31,27,22,0.10), 0 1px 2px rgba(31,27,22,0.06)" },
    },
  },
  plugins: [],
};

export default config;
