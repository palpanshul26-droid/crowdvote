/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        glass: '20px',
        'glass-lg': '24px',
      },
      boxShadow: {
        glass: '0 14px 40px -12px rgba(79, 70, 229, 0.12), 0 4px 16px -4px rgba(15, 23, 42, 0.05)',
        'glass-lg': '0 24px 60px -15px rgba(79, 70, 229, 0.18), 0 8px 24px -6px rgba(15, 23, 42, 0.07)',
      },
    },
  },
  plugins: [],
};
