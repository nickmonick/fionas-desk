import type { Config } from "tailwindcss";

/**
 * Warden brand tokens. Dark mode is the default. One accent (glacier blue by
 * default) for state, the chart line that matters and the focus ring.
 * Everything else is grayscale.
 */
const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // palette lives in css variables (app/globals.css) so the localhost
        // palette panel can change it live. text and neutrals follow the website.
        ink: {
          DEFAULT: "rgb(var(--c-ink) / <alpha-value>)",        // main text
          muted: "rgb(var(--c-ink-muted) / <alpha-value>)",  // secondary text
          dim: "rgb(var(--c-ink-dim) / <alpha-value>)",      // hints
        },
        bg: {
          DEFAULT: "rgb(var(--c-bg) / <alpha-value>)",         // page
          surface: "rgb(var(--c-surface) / <alpha-value>)",    // cards, panels
          raised: "rgb(var(--c-raised) / <alpha-value>)",      // raised panels
          elevated: "rgb(var(--c-raised) / <alpha-value>)",    // same as raised
        },
        line: {
          DEFAULT: "rgb(var(--c-line) / <alpha-value>)",       // hairline
          strong: "rgb(var(--c-line-strong) / <alpha-value>)",
        },
        // single accent, glacier blue by default
        accent: {
          DEFAULT: "rgb(var(--c-accent) / <alpha-value>)",
          weak: "rgb(var(--c-accent-weak) / <alpha-value>)",   // tint behind accent things
          hover: "rgb(var(--c-accent-hover) / <alpha-value>)",
          ink: "rgb(var(--c-on-accent) / <alpha-value>)",      // text on an accent fill
        },

        // Semantic
        ok: "#22C55E",
        warn: "#F59E0B",
        bad: "#BA1616", // the one red, everywhere (2026-11-26)
        danger: {
          DEFAULT: "#BA1616",
          soft: "#FCA5A5",
        },
      },
      fontFamily: {
        sans: [
          "var(--font-sans)",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        mono: [
          "var(--font-geist-mono)",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Consolas",
          "monospace",
        ],
      },
      // a denser scale, matched to the reference dashboard (2026-12-01): the class
      // names stay, only the sizes shrink, so text-base is now 14px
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
      boxShadow: {
        card: "none", // flat cards, like the reference
        pop: "0 30px 80px -20px rgba(0,0,0,0.75)",
      },
      // very subtle corners everywhere. the class names stay, only the sizes shrink,
      // so rounded-2xl on a card is now 4px. rounded-full (dots, switches) is untouched.
      borderRadius: {
        sm: "2px",
        DEFAULT: "3px",
        md: "4px",
        lg: "4px",
        xl: "4px",
        "2xl": "4px",
        "3xl": "4px",
      },
      letterSpacing: {
        tight: "-0.015em",
      },
    },
  },
  plugins: [],
};

export default config;
