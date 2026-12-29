/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#060a14',
          900: '#0a0f1c',
          800: '#111827',
          700: '#1a2333',
          600: '#243044',
        },
      },
    },
  },
  plugins: [],
}
