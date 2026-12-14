# Frontend

Página web para subir facturas de proveedores y ver lo que leyó la IA.
Hecha con React + Vite (JavaScript).

## Arrancar en desarrollo

Necesita Node (versión LTS) y la API corriendo en el puerto 8000.

```bash
npm install
npm run dev
```

Abrir http://localhost:5173. Vite reenvía los pedidos a `/facturas` hacia la API
(ver `vite.config.js`), así que el navegador no tiene problemas de CORS.

## Comandos

- `npm run dev`: servidor de desarrollo con recarga automática.
- `npm run lint`: revisa el código con oxlint.
- `npm run build`: compila la versión final en `dist/`.

## Archivos

- `src/App.jsx`: la página. Lista de facturas, formulario de subida y
  actualización automática mientras hay facturas procesando.
- `src/DetalleFactura.jsx`: el detalle de una factura (proveedor, líneas y totales).
- `src/index.css`: estilos.