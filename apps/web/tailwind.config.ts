import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/**/*.{ts,tsx}",
    "../../packages/ui/src/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cm: {
          stage: "var(--cm-stage)",
          canvas: "var(--cm-canvas)",
          panel: "var(--cm-panel)",
          raised: "var(--cm-raised)",
          hairline: "var(--cm-hairline)",
          boundary: "var(--cm-boundary)",
          ink: "var(--cm-ink)",
          muted: "var(--cm-ink-muted)",
          gold: "var(--cm-gold)",
          "gold-hover": "var(--cm-gold-hover)",
          "gold-ink": "var(--cm-gold-ink)",
          "gold-selected": "var(--cm-gold-selected)",
          success: "var(--cm-success)",
          warning: "var(--cm-warning)",
          error: "var(--cm-error)",
          info: "var(--cm-info)",
        },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        panel: "10px",
        control: "7px",
      },
    },
  },
  plugins: [],
};

export default config;
