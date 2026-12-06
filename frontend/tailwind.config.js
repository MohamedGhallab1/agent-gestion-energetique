/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        fond: '#0b1524',
        panneau: '#101e33',
        carte: '#132640',
        bord: '#1f3554',
      },
    },
  },
  plugins: [],
};
