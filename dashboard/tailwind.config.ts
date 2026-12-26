import type { Config } from "tailwindcss";

/**
 * Nylia design system — "Iris" dark-first identity.
 * Ink surfaces, iris-violet primary, restrained neutrals. Red is reserved
 * for destructive/security semantics, never brand chrome.
 */
const iris = {
  50: "#f1efff", 100: "#e3deff", 200: "#c9c2ff", 300: "#a89bff",
  400: "#8b7bff", 500: "#7c6cff", 600: "#6953f5", 700: "#563fd8",
  800: "#4533ad", 900: "#382c86", 950: "#1d1850",
};
const ink = {
  950: "#07070d", 900: "#0c0c15", 850: "#101019", 800: "#14141f",
  700: "#1b1b29", 600: "#262638",
};

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        ink,
        iris,
        primary: {
          DEFAULT: iris[500],
          hover: iris[600],
          glow: "rgba(124, 108, 255, 0.45)",
        },
        secondary: { DEFAULT: ink[800], light: ink[700] },
        accent: {
          red: "rgba(239, 68, 68, 0.1)",
          glass: "rgba(255, 255, 255, 0.03)",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["var(--font-sora)", "Sora", "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        outfit: ["var(--font-sora)", "Sora", "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      boxShadow: {
        lift: "0 18px 50px -18px rgba(0,0,0,0.65)",
        glow: "0 10px 40px -10px rgba(124,108,255,0.55)",
        card: "0 1px 0 0 rgba(255,255,255,0.04) inset, 0 18px 40px -24px rgba(0,0,0,0.8)",
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "gradient-conic": "conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))",
        "iris-sheen": "linear-gradient(120deg, #7c6cff 0%, #5b8cff 55%, #22d3ee 130%)",
      },
      borderRadius: { "4xl": "2rem", "5xl": "2.5rem" },
    },
  },
  plugins: [],
};
export default config;
