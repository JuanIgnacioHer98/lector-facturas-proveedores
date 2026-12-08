from pathlib import Path

# Carpeta datos_prueba/facturas, calculada a partir de la ubicación de este archivo
FACTURAS = Path(__file__).parents[2] / "datos_prueba" / "facturas"


def test_subir_un_pdf_crea_la_factura(cliente, empresa, almacen_temporal):
    # Preparar
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "pendiente"
    assert len(list(almacen_temporal.iterdir())) == 1  # se guardó un PDF en disco


def test_subir_el_mismo_pdf_dos_veces_da_409(cliente, empresa):
    # Preparar
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()

    # Ejecutar
    primera = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )
    segunda = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    assert primera.status_code == 201
    assert primera.json()["estado"] == "pendiente"
    assert segunda.status_code == 409
    assert segunda.json()["detail"] == "Esta factura ya fue subida"
