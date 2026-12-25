/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        midnight: "#0B1222",
        surface: "#111C32",
        "surface-soft": "#16233E",
        violet: {
          accent: "#956BFF",
        },
        cyan: {
          accent: "#55D9ED",
        },
        lavender: {
          accent: "#B9A0FF",
        },
        ink: "#F5F7FF",
        muted: "#A7B0C5",
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "'Inter'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
      boxShadow: {
        glass: "0 20px 50px rgba(3, 8, 20, 0.55)",
        glow: "0 0 36px rgba(149, 107, 255, 0.22)",
        cyan: "0 0 28px rgba(85, 217, 237, 0.2)",
      },
    },
  },
  plugins: [],
};
