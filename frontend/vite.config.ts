import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig(({ command, isPreview, mode }) => ({
  plugins: [react()],
  // Vercel serves the frontend service at /. FastAPI self-hosting mounts /app/.
  base: mode === 'vercel' ? '/' : command === 'build' || isPreview ? '/app/' : '/',
  server: {
    host: '127.0.0.1',
    port: mode === 'vercel' ? Number(process.env.PORT || '5174') : 5173,
    strictPort: true,
    // Vercel's ingress owns /api; its backend receives the original prefix.
    proxy: mode === 'vercel' ? undefined : {
      '/api': {
        target: process.env.GST_API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: false,
        rewrite: (path) => path.replace(/^\/api(?=\/)/, ''),
      },
    },
  },
  test: { environment: 'jsdom', setupFiles: ['./tests/setup.ts'], css: false },
}));
