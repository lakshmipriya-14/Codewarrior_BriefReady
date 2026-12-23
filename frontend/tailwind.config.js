/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: '#183153',
          50: '#EEF2F7',
          100: '#D5E0EC',
          200: '#ABC1D9',
          600: '#1E3D66',
          700: '#183153',
          800: '#122540',
          900: '#0C1A2E',
        },
        tealbrand: {
          DEFAULT: '#00897B',
          50: '#E0F2F1',
          100: '#B2DFDB',
          200: '#80CBC4',
          600: '#00897B',
          700: '#007367',
          800: '#005C52',
        },
        mintblue: {
          mint: '#DDF5EF',
          ice: '#E8F3FF',
          dark: '#204B51',
          teal: '#0D9488',
          blue: '#3B82F6',
        },
        accent: {
          DEFAULT: '#2563EB',
          50: '#EFF6FF',
          100: '#DBEAFE',
          600: '#2563EB',
          700: '#1D4ED8',
        },
        surface: '#F8FAFC',
        ink: '#475569',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)',
        elevated: '0 10px 30px -10px rgba(24, 49, 83, 0.14)',
        mintcard: '0 18px 42px -18px rgba(32, 75, 81, 0.22)',
      },
    },
  },
  plugins: [],
};
