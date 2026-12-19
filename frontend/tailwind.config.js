/** @type {import('tailwindcss').Config} */
// Tokens shared with the product site (frontend/site): the swap-pastels palette, Urbanist + DM Mono, soft radius.
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Urbanist Variable"', "Urbanist", "system-ui", "sans-serif"],
        mono: ['"DM Mono"', "ui-monospace", "Consolas", "monospace"],
      },
      colors: {
        // ink ramp: 900 is the site's ink, 500 its muted; the light steps are tints of the ground for rules and fills
        ink: { 900: "#141414", 700: "#2e3343", 500: "#4a5068", 400: "#5a6176", 300: "#a3b0bf", 200: "#d2dce6", 100: "#e5edf3", 50: "#eef4f8" },
        ground: { DEFAULT: "#c3d7e5", 2: "#d0e0eb", 3: "#b4cadb" },
        paper: "#f7fbfd",
        accent: { DEFAULT: "#0f5257", 600: "#0c4246", 50: "#e2eeee" },
        eng: "#257de0", cre: "#f47230", man: "#00b894", sha: "#f2a600",
        warn: "#9a4a07", ok: "#05674a", bad: "#a3191b",
      },
      borderRadius: { sm: "8px", md: "12px", lg: "20px", btn: "8px" },
      maxWidth: { prose: "68ch" },
      letterSpacing: { display: "-0.03em" },
    },
  },
  plugins: [],
};
