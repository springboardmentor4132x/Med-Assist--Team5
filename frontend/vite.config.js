import path from 'node:path'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      react: path.resolve(__dirname, 'node_modules/react'),
      'react-dom': path.resolve(__dirname, 'node_modules/react-dom'),
      'chart.js': path.resolve(__dirname, 'node_modules/chart.js'),
      'react-chartjs-2': path.resolve(__dirname, 'node_modules/react-chartjs-2'),
    },
  },
  server: {
    fs: {
      allow: ['..'],
    },
  },
})
