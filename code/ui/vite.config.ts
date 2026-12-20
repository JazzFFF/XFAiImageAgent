import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 端口权威：all_docs/ports.md · 3101
export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    port: 3101,
    strictPort: true,
    host: '127.0.0.1',
  },
  envPrefix: ['VITE_', 'TAURI_'],
  build: {
    target: 'esnext',
    // Vite 8 + rolldown：避免依赖已剥离的 transformWithEsbuild
    minify: true,
    sourcemap: !!process.env.TAURI_DEBUG,
  },
})
