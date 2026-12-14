import { useEffect, useState } from 'react'

function App() {
  const [facturas, setFacturas] = useState([])

  useEffect(() => {
    async function cargarFacturas() {
      const respuesta = await fetch('/facturas')
      const datos = await respuesta.json()
      setFacturas(datos)
    }
    cargarFacturas()
  }, [])

  return (
    <main>
      <h1>Facturas de proveedores</h1>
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
            <tr key={factura.id}>
              <td>{factura.id}</td>
              <td>{factura.numero ?? '—'}</td>
              <td>{factura.fecha_emision ?? '—'}</td>
              <td>{factura.total ?? '—'}</td>
              <td>{factura.estado}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  )
}

export default App