import { useEffect, useState } from 'react'

import DetalleFactura from './DetalleFactura.jsx'

// Pide la lista de facturas a la API (GET /facturas)
async function pedirFacturas() {
  const respuesta = await fetch('/facturas')
  return respuesta.json()
}

function App() {
  const [facturas, setFacturas] = useState([])
  const [archivo, setArchivo] = useState(null)
  const [mensaje, setMensaje] = useState('')
  const [detalle, setDetalle] = useState(null) // la factura abierta, o null si no hay ninguna

  // Al abrir la página: pedir las facturas y guardarlas
  useEffect(() => {
    pedirFacturas().then(setFacturas)
  }, [])

  // Mientras alguna factura esté "procesando", volver a pedir la lista cada 3 segundos
  const hayProcesando = facturas.some((factura) => factura.estado === 'procesando')

  useEffect(() => {
    if (!hayProcesando) {
      return
    }
    const temporizador = setInterval(() => {
      pedirFacturas().then(setFacturas)
    }, 3000)
    return () => clearInterval(temporizador) // al terminar, se apaga
  }, [hayProcesando])

  // Al hacer clic en una fila: pedir el detalle de esa factura (GET /facturas/{id})
  async function verDetalle(id) {
    const respuesta = await fetch(`/facturas/${id}`)
    setDetalle(await respuesta.json())
  }

  async function subirFactura(evento) {
    evento.preventDefault() // sin esto, el navegador recargaría la página al enviar
    if (archivo === null) {
      setMensaje('Elegí un PDF primero.')
      return
    }

    const formulario = new FormData()
    formulario.append('archivo', archivo) // mismo nombre que el parámetro de subir_factura
    const respuesta = await fetch('/facturas', { method: 'POST', body: formulario })
    const datos = await respuesta.json()

    if (respuesta.ok) {
      setMensaje(`Factura ${datos.id} subida. Estado: ${datos.estado}.`)
      setFacturas(await pedirFacturas())
    } else {
      setMensaje(`No se pudo subir: ${datos.detail}`)
    }
  }

  return (
    <main>
      <h1>Facturas de proveedores</h1>

      <form onSubmit={subirFactura}>
        <input
          type="file"
          accept="application/pdf"
          onChange={(evento) => setArchivo(evento.target.files[0])}
        />
        <button type="submit">Subir</button>
      </form>
      {mensaje && <p>{mensaje}</p>}

      <table>
        <thead>
          <tr>
            <th>Id</th>
            <th>Número</th>
            <th>Fecha</th>
            <th>Total</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          {facturas.map((factura) => (
            <tr key={factura.id} className="fila" onClick={() => verDetalle(factura.id)}>
              <td>{factura.id}</td>
              <td>{factura.numero ?? '—'}</td>
              <td>{factura.fecha_emision ?? '—'}</td>
              <td>{factura.total ?? '—'}</td>
              <td>{factura.estado}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {detalle && <DetalleFactura factura={detalle} alCerrar={() => setDetalle(null)} />}
    </main>
  )
}

export default App