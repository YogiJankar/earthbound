/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#030712',
          900: '#050b18',
          850: '#081226',
          800: '#0d1b36',
          700: '#15274a',
        },
        cyan: {
          electric: '#00e5ff',
          ice: '#7dd3fc',
        },
        gold: {
          accent: '#f5c542',
        },
      },
      fontFamily: {
        display: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
    },
  },
  plugins: [],
};
