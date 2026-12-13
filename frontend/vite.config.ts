import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Listen on this computer only by default. Docker passes --host 0.0.0.0 itself.
    host: process.env.VITE_DEV_HOST ?? 'localhost',
    proxy: {
      '/api': {
        target: process.env.VITE_PROXY_TARGET ?? 'http://localhost:8000',
        changeOrigin: true,
        // Adds X-Forwarded-For so the backend can rate-limit by the real client address.
        xfwd: true,
      },
    },
  },
});
