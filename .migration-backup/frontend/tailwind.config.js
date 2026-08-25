/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#12151C",
        panel: "#1A2029",
        "panel-raised": "#212938",
        border: "#2B3242",
        ink: "#E7EAF0",
        "ink-muted": "#8993A6",
        "ink-faint": "#5B6478",
        amber: {
          DEFAULT: "#F2B84B",
          dim: "#7A5F2A",
        },
        cyan: {
          DEFAULT: "#5EC8D8",
          dim: "#2E5960",
        },
        signal: {
          DEFAULT: "#4ADE80",
          dim: "#28563A",
        },
        coral: {
          DEFAULT: "#F0685C",
          dim: "#5C2E2A",
        },
      },
      fontFamily: {
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "'IBM Plex Mono'",
          "'JetBrains Mono'",
          "Menlo",
          "Consolas",
          "monospace",
        ],
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "'Segoe UI'",
          "Inter",
          "Roboto",
          "sans-serif",
        ],
        arabic: [
          "'Noto Sans Arabic'",
          "'Segoe UI'",
          "Tahoma",
          "system-ui",
          "sans-serif",
        ],
      },
      boxShadow: {
        panel: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.5)",
      },
    },
  },
  plugins: [],
};
