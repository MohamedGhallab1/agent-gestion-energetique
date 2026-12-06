import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Le frontend appelle /api, relayé vers l'API FastAPI sur le port 8000
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000' } },
  preview: { port: 5173, proxy: { '/api': 'http://localhost:8000' } },
});
