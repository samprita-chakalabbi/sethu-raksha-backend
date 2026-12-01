/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ['"Schibsted Grotesk"', "system-ui", "Segoe UI", "sans-serif"] },
      colors: {
        navy: { 950: "#080F24", 900: "#0C1630", 800: "#12214A", 700: "#1B2E63", 600: "#2A417F" },
        mist: { 50: "#F7F8FB", 100: "#EEF1F7", 200: "#DDE3EF", 300: "#C2CBDD" },
        ink: { 900: "#0C1630", 700: "#33415F", 500: "#5F6C8A" },
        brand: { orange: "#FF7A1A", cyan: "#22D3EE", cyanDeep: "#0891B2" },
        risk: { low: "#16A34A", medium: "#EAB308", high: "#F97316", critical: "#DC2626" },
      },
    },
  },
  plugins: [],
};
