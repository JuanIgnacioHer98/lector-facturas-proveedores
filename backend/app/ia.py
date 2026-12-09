"""Única puerta de entrada a Gemini: ningún otro archivo del proyecto llama a la IA.

- ClienteGemini: el cliente real. Manda el PDF + PROMPT_EXTRACCION y pide que la respuesta
  tenga exactamente la forma de FacturaExtraida ("salida estructurada").
- ClienteFalso: devuelve una respuesta fija sin llamar a nadie. Lo usan los tests.
- get_cliente_ia: dependencia de FastAPI. Los tests la sustituyen por un ClienteFalso.

extraer() nunca lanza excepciones: si algo falla, lo devuelve en ResultadoExtraccion.error.
Así quien la llama puede guardar el intento (tabla extracciones) y marcar la factura con error.
"""

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.config import get_settings
from app.esquemas import FacturaExtraida
from app.prompts import PROMPT_EXTRACCION


@dataclass
class ResultadoExtraccion:
    """Un intento de extracción. Se corresponde con una fila de la tabla extracciones."""

    modelo: str
    duracion_ms: int
    json_ia: dict[str, Any] | None = None  # la respuesta tal cual la dio la IA (para auditar)
    datos: FacturaExtraida | None = None  # la misma respuesta, validada con Pydantic
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


class ClienteIA(Protocol):
    """Lo que tiene que saber hacer cualquier cliente de IA (el real y el falso)."""

    modelo: str

    def extraer(self, pdf: bytes) -> ResultadoExtraccion: ...


def interpretar(texto: str | None, modelo: str, duracion_ms: int) -> ResultadoExtraccion:
    """Convierte el texto JSON que devolvió la IA en un ResultadoExtraccion."""
    if not texto:
        return ResultadoExtraccion(modelo, duracion_ms, error="La IA devolvió una respuesta vacía")
    try:
        json_ia = json.loads(texto)
    except json.JSONDecodeError:
        return ResultadoExtraccion(modelo, duracion_ms, error="La IA no devolvió un JSON válido")
    try:
        # model_validate_json lee los importes directamente como Decimal, sin pasar por float
        datos = FacturaExtraida.model_validate_json(texto)
    except ValidationError as error:
        return ResultadoExtraccion(
            modelo,
            duracion_ms,
            json_ia=json_ia,
            error=f"La respuesta no tiene el formato esperado: {error}",
        )
    return ResultadoExtraccion(modelo, duracion_ms, json_ia=json_ia, datos=datos)


def _ms_desde(inicio: float) -> int:
    return int((time.perf_counter() - inicio) * 1000)


class ClienteGemini:
    def __init__(self, api_key: str, modelo: str) -> None:
        self.api_key = api_key
        self.modelo = modelo

    def extraer(self, pdf: bytes) -> ResultadoExtraccion:
        if not self.api_key:
            return ResultadoExtraccion(self.modelo, 0, error="Falta GEMINI_API_KEY en el .env")

        inicio = time.perf_counter()
        try:
            cliente = genai.Client(api_key=self.api_key)
            respuesta = cliente.models.generate_content(
                model=self.modelo,
                contents=[
                    types.Part.from_bytes(data=pdf, mime_type="application/pdf"),
                    PROMPT_EXTRACCION,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=FacturaExtraida,  # Gemini responde con esta forma
                    temperature=0,  # sin "creatividad": mismo PDF, misma respuesta
                ),
            )
            texto = respuesta.text
        except Exception as error:  # red caída, clave inválida, límite diario agotado (429)...
            return ResultadoExtraccion(
                self.modelo, _ms_desde(inicio), error=f"Error al llamar a Gemini: {error}"
            )
        return interpretar(texto, self.modelo, _ms_desde(inicio))


class ClienteFalso:
    """Cliente para tests: no llama a nadie y siempre devuelve la respuesta que le des."""

    modelo = "falso"

    def __init__(self, respuesta: str | None = None, error: str | None = None) -> None:
        self.respuesta = respuesta  # texto JSON, como el que devolvería Gemini
        self.error = error  # o un error, para simular que Gemini falló
        self.pdfs_recibidos: list[bytes] = []  # para comprobar en los tests qué se le mandó

    def extraer(self, pdf: bytes) -> ResultadoExtraccion:
        self.pdfs_recibidos.append(pdf)
        if self.error:
            return ResultadoExtraccion(self.modelo, 0, error=self.error)
        return interpretar(self.respuesta, self.modelo, 0)


def get_cliente_ia() -> ClienteIA:
    """Dependencia de FastAPI: el cliente real, configurado con el .env."""
    ajustes = get_settings()
    return ClienteGemini(api_key=ajustes.gemini_api_key, modelo=ajustes.gemini_model)


if __name__ == "__main__":
    # Prueba manual con una factura (gasta 1 llamada del cupo diario de Gemini):
    #   uv run python -m app.ia ../datos_prueba/facturas/factura_01.pdf
    resultado = get_cliente_ia().extraer(Path(sys.argv[1]).read_bytes())
    print(f"Modelo: {resultado.modelo} ({resultado.duracion_ms} ms)")
    if resultado.datos is not None:
        print(resultado.datos.model_dump_json(indent=2))
    else:
        print(f"Error: {resultado.error}")
