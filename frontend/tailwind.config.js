/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ['"Atkinson Hyperlegible"', "system-ui", "sans-serif"] },
      colors: {
        ink: { 900: "#18212f", 700: "#334155", 500: "#5b6678", 400: "#687282", 300: "#a9b1bd", 200: "#d5dae1", 100: "#e9ecf1", 50: "#f4f6f9" },
        eng: "#257de0", cre: "#f47230", man: "#00b894", sha: "#f2a600",
        warn: "#b45309", ok: "#047857", bad: "#b91c1c",
      },
      maxWidth: { prose: "72ch" },
    },
  },
  plugins: [],
};
