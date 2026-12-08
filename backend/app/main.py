"""Punto de entrada de la API.

Uvicorn arranca este objeto `app`:  uvicorn app.main:app
La documentación interactiva se genera sola en /docs.
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db
from app.rutas import facturas

app = FastAPI(
    title="Lector de facturas de proveedores",
    version="0.1.0",
)

app.include_router(facturas.router)


@app.get("/salud")
def salud(db: Annotated[Session, Depends(get_db)], response: Response) -> dict[str, str]:
    """Comprueba que la API está viva y que llega a la base de datos.

    Devuelve 503 si la BD no responde, para que Docker o un monitor lo detecten.
    """
    try:
        db.execute(text("SELECT 1"))
        estado_bd = "ok"
    except SQLAlchemyError:
        estado_bd = "error"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"estado": "ok", "bd": estado_bd}
