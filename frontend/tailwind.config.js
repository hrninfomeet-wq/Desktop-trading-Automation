/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        terminal: {
          bg: "#0d1117",
          panel: "#151b23",
          panel2: "#1d2630",
          line: "#2f3b49",
          text: "#e6edf3",
          muted: "#91a4b7",
          green: "#29d391",
          red: "#ff5d6c",
          amber: "#f4b740",
          cyan: "#46d9d2",
          blue: "#63a7ff"
        }
      }
    }
  },
  plugins: []
};
