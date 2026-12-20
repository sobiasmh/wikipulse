import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Share the root .env with the backend. Only names starting with VITE_ reach the browser.
  envDir: '..',
})
