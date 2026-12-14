from pathlib import Path

from sqlalchemy import select

from app.modelos import Empresa, EstadoProveedor, Factura, LineaFactura, OrigenFactura, Proveedor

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
    assert respuesta.json()["estado"] == "procesando"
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
    assert primera.json()["estado"] == "procesando"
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
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    ia_falsa.error = "429: cupo diario agotado"

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    # 201 aunque la IA falle: la factura se guarda igual y se puede reintentar
    assert respuesta.status_code == 201
    # el error se ve en el detalle, porque la extracción corre en segundo plano
    detalle = cliente.get(f"/facturas/{respuesta.json()['id']}")
    assert detalle.json()["estado"] == "error_extraccion"


def test_se_guardan_las_lineas_que_lee_la_ia(cliente, empresa, ia_falsa, db):
    # Preparar
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    ia_falsa.respuesta = """
    {
      "numero": "F-0001",
      "lineas": [
        {"concepto": "Horas de consultoría", "cantidad": 6, "precio_unitario": 55,
         "tipo_iva": 21, "importe": 330},
        {"concepto": "Desplazamiento", "importe": null}
      ]
    }
    """

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    assert respuesta.status_code == 201
    lineas = db.scalars(
        select(LineaFactura)
        .where(LineaFactura.factura_id == respuesta.json()["id"])
        .order_by(LineaFactura.id)
    ).all()
    assert len(lineas) == 2
    assert lineas[0].concepto == "Horas de consultoría"
    # un dato que la IA no pudo leer se guarda vacío, no se inventa
    assert lineas[1].importe is None


def test_se_crea_el_proveedor_como_pendiente(cliente, empresa, ia_falsa, db):
    # Preparar
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    ia_falsa.respuesta = (
        '{"proveedor_nif": "B12345678", "proveedor_nombre": "Suministros Ejemplo S.L."}'
    )

    # Ejecutar
    respuesta = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    # Comprobar
    assert respuesta.status_code == 201
    proveedores = db.scalars(select(Proveedor).where(Proveedor.empresa_id == empresa.id)).all()
    assert len(proveedores) == 1
    assert proveedores[0].nif == "B12345678"
    # un proveedor nuevo queda pendiente hasta que una persona lo verifique
    assert proveedores[0].estado == EstadoProveedor.PENDIENTE


def test_listar_facturas_devuelve_las_subidas(cliente, empresa):
    # Preparar: para listar facturas, primero tiene que haber una
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    cliente.post("/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")})

    # Ejecutar
    respuesta = cliente.get("/facturas")

    # Comprobar
    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 1
    assert respuesta.json()[0]["numero"] == "F-0001"


def test_ver_factura_devuelve_el_detalle(cliente, empresa):
    with open(FACTURAS / "factura_01.pdf", "rb") as f:
        subida = cliente.post(
            "/facturas", files={"archivo": ("factura_01.pdf", f, "application/pdf")}
        )
    factura_id = subida.json()["id"]

    respuesta = cliente.get(f"/facturas/{factura_id}")

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == factura_id
    assert respuesta.json()["numero"] == "F-0001"


def test_ver_factura_inexistente_da_404(cliente, empresa):
    respuesta = cliente.get("/facturas/999999")

    assert respuesta.status_code == 404


def test_otra_empresa_no_puede_ver_mi_factura(cliente, db, empresa):
    # Preparar: una factura que pertenece a OTRA empresa, creada directo en la base
    otra = Empresa(nombre="Otra Empresa S.L.", nif="B11111111")
    db.add(otra)
    db.flush()
    factura_ajena = Factura(
        empresa_id=otra.id, hash_pdf="x" * 64, ruta_pdf="no/importa.pdf", origen=OrigenFactura.WEB
    )
    db.add(factura_ajena)
    db.flush()

    # Ejecutar: la empresa "actual" (la del fixture) intenta verla
    respuesta = cliente.get(f"/facturas/{factura_ajena.id}")

    # Comprobar: 404, como si no existiera
    assert respuesta.status_code == 404


def test_reintentar_extraccion_completa_la_factura(cliente, empresa, ia_falsa):
    # Preparar: se sube la factura con la IA fallando
    ia_falsa.error = "503: Gemini saturado"
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    subida = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )
    detalle = cliente.get(f"/facturas/{subida.json()['id']}")
    assert detalle.json()["estado"] == "error_extraccion"

    # la IA se recupera: ya no hay error
    ia_falsa.error = None
    # Ejecutar
    respuesta = cliente.post(f"/facturas/{subida.json()['id']}/extraer")

    # Comprobar
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "extraida"
    assert respuesta.json()["numero"] == "F-0001"


def test_reintentar_una_factura_ya_extraida_da_409(cliente, empresa):
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()
    subida = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )

    respuesta = cliente.post(f"/facturas/{subida.json()['id']}/extraer")

    assert respuesta.status_code == 409


def test_reintentar_una_factura_inexistente_da_404(cliente, empresa):
    respuesta = cliente.post("/facturas/999999/extraer")

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Factura no encontrada"


def test_subir_responde_procesando_y_despues_queda_extraida(cliente, empresa):
    pdf = (FACTURAS / "factura_01.pdf").read_bytes()

    subida = cliente.post(
        "/facturas", files={"archivo": ("factura_01.pdf", pdf, "application/pdf")}
    )
    detalle = cliente.get(f"/facturas/{subida.json()['id']}")

    assert subida.json()["estado"] == "procesando"
    assert detalle.json()["estado"] == "extraida"
    assert detalle.json()["numero"] == "F-0001"
