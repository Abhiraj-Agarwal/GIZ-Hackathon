/** @type {import('tailwindcss').Config} */
// Tokens shared with the product site (frontend/site): neutral greys + one teal accent, Urbanist + DM Mono, soft radius.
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
        // Greys carry everything; teal is the one accent (actions, the selected item, the one thing to look at).
        ink: { 900: "#141414", 700: "#2f333a", 500: "#4b5260", 400: "#5f6672", 300: "#a9aeb7", 200: "#d9dce1", 100: "#eceef1", 50: "#f5f6f8" },
        ground: { DEFAULT: "#f3f4f6", 2: "#e9ebee", 3: "#dfe2e6" },
        paper: "#ffffff",
        accent: { DEFAULT: "#0f5257", 600: "#0c4246", 50: "#e7f0f0" },
        warn: "#9a4a07", ok: "#05674a", bad: "#a3191b",
      },
      borderRadius: { sm: "8px", md: "12px", lg: "20px", btn: "8px" },
      maxWidth: { prose: "68ch" },
      letterSpacing: { display: "-0.03em" },
      // One step larger than Tailwind's default so every label reads at a glance (projector and laptop).
      fontSize: { xs: ["13px", "1.45"], sm: ["15px", "1.5"], base: ["17px", "1.55"], lg: ["19px", "1.5"] },
    },
  },
  plugins: [],
};
