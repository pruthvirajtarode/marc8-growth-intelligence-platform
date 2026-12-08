/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#071124",
          900: "#0B1933",
          800: "#12264A",
          700: "#1E3A6B",
        },
        marc: {
          cyan: "#0095D9",
          magenta: "#E41759",
          yellow: "#FBC02D",
        },
      },
    },
  },
  plugins: [],
};
