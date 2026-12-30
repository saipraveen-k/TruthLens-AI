/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#14213D',
        body: '#3D4963',
        rule: '#CBD4E3',
        desk: '#E8EDF5',
        pencil: '#1F4FD8',
        marker: '#FFE45C',
        error: '#A8201A',
      },
      fontFamily: {
        sans: ['"Schibsted Grotesk Variable"', 'system-ui', 'sans-serif'],
        article: ['"Newsreader Variable"', 'Georgia', 'serif'],
      },
    },
  },
};
