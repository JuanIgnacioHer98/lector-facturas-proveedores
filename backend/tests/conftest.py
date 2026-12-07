"""Configuración compartida de los tests (pytest la carga automáticamente).

Los tests usan una base de datos Postgres real:
- en local, la de docker compose (puerto 5432),
- en el CI, el servicio Postgres que levanta GitHub Actions.
"""

import os

# Debe definirse antes de importar la app, porque app.db crea el engine al importarse.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://facturas:cambia-esta-contraseña@localhost:5432/facturas",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def cliente():
    """Cliente HTTP que llama a la API sin levantar un servidor."""
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
