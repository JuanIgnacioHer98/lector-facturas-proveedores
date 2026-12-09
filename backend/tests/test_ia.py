"""Tests de app/ia.py. Ninguno llama a Gemini: se prueba todo lo que rodea a la llamada."""

from decimal import Decimal

from app.ia import ClienteFalso, ClienteGemini, interpretar

RESPUESTA_CORRECTA = """
{
  "proveedor_nombre": "Lucía Ferrándiz Olmo",
  "proveedor_nif": "86848884X",
  "cliente_nif": "B19985001",
  "numero": "LF-2026-083",
  "fecha_emision": "2026-11-04",
  "fecha_vencimiento": "2026-12-04",
  "lineas": [
    {"concepto": "Horas de consultoría", "cantidad": 6, "precio_unitario": 55.00,
     "tipo_iva": 21, "importe": 330.00}
  ],
  "base_imponible": 330.00,
  "cuota_iva": 69.30,
  "total": 399.30
}
"""


def test_interpretar_una_respuesta_correcta():
    resultado = interpretar(RESPUESTA_CORRECTA, modelo="m", duracion_ms=5)

    assert resultado.ok
    assert resultado.datos.numero == "LF-2026-083"
    assert resultado.datos.total == Decimal("399.30")  # Decimal exacto, nunca float
    assert resultado.datos.lineas[0].importe == Decimal("330.00")
    assert resultado.json_ia["proveedor_nif"] == "86848884X"  # se guarda la respuesta original


def test_interpretar_acepta_campos_que_la_ia_no_encontro():
    resultado = interpretar('{"numero": null, "total": 100}', modelo="m", duracion_ms=5)

    assert resultado.ok
    assert resultado.datos.numero is None
    assert resultado.datos.lineas == []


def test_interpretar_una_respuesta_vacia_da_error():
    resultado = interpretar("", modelo="m", duracion_ms=5)

    assert not resultado.ok
    assert resultado.error == "La IA devolvió una respuesta vacía"


def test_interpretar_algo_que_no_es_json_da_error():
    resultado = interpretar("Lo siento, no puedo leer esta factura", modelo="m", duracion_ms=5)

    assert not resultado.ok
    assert resultado.error == "La IA no devolvió un JSON válido"


def test_interpretar_un_json_con_formato_incorrecto_da_error_pero_guarda_el_json():
    resultado = interpretar('{"total": "mil euros"}', modelo="m", duracion_ms=5)

    assert not resultado.ok
    assert resultado.error.startswith("La respuesta no tiene el formato esperado")
    assert resultado.json_ia == {"total": "mil euros"}  # para poder ver qué respondió


def test_cliente_gemini_sin_clave_da_error_sin_llamar_a_nadie():
    resultado = ClienteGemini(api_key="", modelo="m").extraer(b"%PDF-1.4")

    assert not resultado.ok
    assert resultado.error == "Falta GEMINI_API_KEY en el .env"


def test_cliente_falso_devuelve_su_respuesta_y_recuerda_el_pdf():
    cliente = ClienteFalso(respuesta=RESPUESTA_CORRECTA)

    resultado = cliente.extraer(b"%PDF-1.4 prueba")

    assert resultado.ok
    assert resultado.modelo == "falso"
    assert cliente.pdfs_recibidos == [b"%PDF-1.4 prueba"]


def test_cliente_falso_puede_simular_un_error():
    resultado = ClienteFalso(error="429: cupo diario agotado").extraer(b"%PDF-1.4")

    assert not resultado.ok
    assert resultado.error == "429: cupo diario agotado"
