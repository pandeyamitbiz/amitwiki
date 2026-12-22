import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// In dev, /admin calls go to the local API. In production the admin and API share Cloudflare Access.
export default defineConfig({ plugins: [react()], server: { proxy: { '/admin': 'http://localhost:8080' } } });
