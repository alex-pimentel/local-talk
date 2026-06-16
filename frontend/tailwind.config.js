/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        surface: "#0f0f13",
        "surface-2": "#1a1a24",
        accent: "#7c3aed",
        "accent-light": "#a78bfa",
      },
    },
  },
  plugins: [],
};
