import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          red: "var(--brand-red)",
          "red-hover": "var(--brand-red-hover)",
          cta: "var(--brand-cta)",
          "cta-hover": "var(--brand-cta-hover)",
          blue: "var(--brand-blue)",
        },
        surface: {
          page: "var(--bg-page)",
          muted: "var(--bg-surface)",
          hover: "var(--bg-surface-hover)",
        },
        ink: {
          primary: "var(--text-primary)",
          strong: "var(--text-strong)",
          secondary: "var(--text-secondary)",
          "on-muted": "var(--text-on-muted)",
        },
        line: {
          DEFAULT: "var(--border-subtle)",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
      },
      borderRadius: {
        card: "6px",
        control: "4px",
        pill: "9999px",
      },
    },
  },
  plugins: [],
};

export default config;
