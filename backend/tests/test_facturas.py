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
    assert respuesta.json()["estado"] == "extraida"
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
    assert primera.json()["estado"] == "extraida"
    assert segunda.status_code == 409
    assert segunda.json()["detail"] == "Esta factura ya fue subida"


def test_subir_un_archivo_que_no_es_pdf_da_400(cliente, empresa):
    # Preparar
    contenido = b"esto no es un pdf"

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura.pdf", contenido, "application/pdf")}
    )

    # Comprobar
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "El archivo no es un PDF"


def test_archivo_vacio_da_400(cliente, empresa):
    # Preparar
    contenido = b""

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura.pdf", contenido, "application/pdf")}
    )

    # Comprobar
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "El archivo está vacío"


def test_si_la_ia_falla_la_factura_queda_con_error_de_extraccion(cliente, empresa, ia_falsa):
    # Preparar
    #   leé factura_01.pdf (como en los otros tests)
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    #   hacé que la IA falsa falle (la línea de arriba)
    ia_falsa.error = "429: cupo diario agotado"

    # Ejecutar
    #   subí el PDF
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    #   el código es 201 (la factura se guardó igual)
    assert respuesta.status_code == 201
    #   el estado es "error_extraccion"
    assert respuesta.json()["estado"] == "error_extraccion"
