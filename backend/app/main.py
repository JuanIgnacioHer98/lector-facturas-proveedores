"""Punto de entrada de la API.

Uvicorn arranca este objeto `app`:  uvicorn app.main:app
La documentación interactiva se genera sola en /docs.
"""

from fastapi import FastAPI

app = FastAPI(
    title="Lector de facturas de proveedores",
    version="0.1.0",
)


@app.get("/salud")
def salud() -> dict[str, str]:
    """Comprobación de que la API está viva (la usan Docker y el CI)."""
    return {"estado": "ok"}
