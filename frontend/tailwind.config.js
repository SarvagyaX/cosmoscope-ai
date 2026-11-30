/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Space Grotesk", "Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      colors: {
        cosmos: {
          bg: "#050814",
          panel: "#0b1124",
          surface: "#111936",
          border: "#1e294b",
          cyan: "#38bdf8",
          violet: "#8b5cf6",
          blue: "#3b82f6",
        },
      },
    },
  },
  plugins: [],
};
