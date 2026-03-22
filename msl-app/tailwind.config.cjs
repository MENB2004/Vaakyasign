/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  darkMode: "class", // enable dark mode via class strategy
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#0ea5a4", // teal
          50: "#f0fbfa",
          100: "#e6f8f7",
          500: "#0ea5a4",
          700: "#0c8684",
        },
        sun: "#f59e0b",   // amber
        mag: "#ec4899",   // pink/magenta
        surface: "#F8FAFC", // light background
      },
      boxShadow: {
        soft: "0 6px 20px rgba(2,6,23,0.08)",
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.5rem",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
