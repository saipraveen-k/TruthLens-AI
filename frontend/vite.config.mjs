import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  envPrefix: 'REACT_APP_',

  server: {
    port: 3000,
    proxy: { '/api': 'http://localhost:8000' }
  }
});
