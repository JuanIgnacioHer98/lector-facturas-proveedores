import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Los pedidos a /facturas se reenvían a la API (puerto 8000). Para el navegador,
    // todo viene del mismo puerto (5173), así que no hay problema de CORS.
    proxy: {
      '/facturas': 'http://localhost:8000',
    },
  },
})