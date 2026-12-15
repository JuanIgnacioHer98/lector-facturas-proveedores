// Muestra una factura completa: proveedor, fechas, líneas y totales.
// Recibe la factura (lo que devuelve GET /facturas/{id}) y qué hacer al cerrar.
function DetalleFactura({ factura, alCerrar }) {
  const proveedor = factura.proveedor

  return (
    <section className="detalle">
      <h2>Factura {factura.numero ?? `#${factura.id}`}</h2>

      <p>
        <strong>Proveedor:</strong>{' '}
        {proveedor ? `${proveedor.nombre} (${proveedor.nif})` : '—'}
      </p>
      <p>
        <strong>Emisión:</strong> {factura.fecha_emision ?? '—'} ·{' '}
        <strong>Vencimiento:</strong> {factura.fecha_vencimiento ?? '—'}
      </p>

      <table>
        <thead>
          <tr>
            <th>Concepto</th>
            <th>Cantidad</th>
            <th>Precio</th>
            <th>IVA %</th>
            <th>Importe</th>
          </tr>
        </thead>
        <tbody>
          {factura.lineas.map((linea, indice) => (
            <tr key={indice}>
              <td>{linea.concepto ?? '—'}</td>
              <td>{linea.cantidad ?? '—'}</td>
              <td>{linea.precio_unitario ?? '—'}</td>
              <td>{linea.tipo_iva ?? '—'}</td>
              <td>{linea.importe ?? '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <p>
        <strong>Base:</strong> {factura.base_imponible ?? '—'} ·{' '}
        <strong>IVA:</strong> {factura.cuota_iva ?? '—'} ·{' '}
        <strong>Total:</strong> {factura.total ?? '—'}
      </p>

      <button type="button" onClick={alCerrar}>
        Cerrar
      </button>
    </section>
  )
}

export default DetalleFactura