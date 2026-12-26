import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The React app runs on :5173 and forwards every /api request to the Flask server on :5050.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://127.0.0.1:5050' },
  },
})
