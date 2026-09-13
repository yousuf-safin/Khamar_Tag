import type { Config } from "tailwindcss";

/**
 * Design tokens lifted from docs/prototype/khamar-tag-v2.html.
 * The palette is the app's identity — the ear-tag yellow especially.
 * Loaded by globals.css through the Tailwind v4 `@config` directive.
 */
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#EDF1EA",
        card: "#FFFFFF",
        ink: "#14261C",
        soft: "#5B6F62",
        tag: "#E9B93B",
        grass: "#2E7D52",
        alert: "#B4472F",
        milk: "#2B6C8F",
        line: "#D3DCD2",
        // Supporting shades the prototype uses inside cards and badges.
        "tag-ink": "#3A2C05",
        "tag-soft": "#6B550C",
        "paper-deep": "#DCE3DA",
        "avatar": "#E4EBE2",
      },
      borderRadius: {
        sm: "9px",
        DEFAULT: "10px",
        md: "12px",
        lg: "14px",
        xl: "18px",
        phone: "34px",
      },
      fontFamily: {
        sans: ["var(--font-grotesk)", "system-ui", "sans-serif"],
        bn: ["var(--font-siliguri)", "sans-serif"],
      },
      maxWidth: {
        phone: "414px",
      },
      boxShadow: {
        phone: "0 30px 60px -20px rgba(20, 38, 28, 0.45)",
        fab: "0 8px 18px -6px rgba(20, 38, 28, 0.5)",
      },
    },
  },
};

export default config;
