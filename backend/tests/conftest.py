"""Configuración compartida de los tests (pytest la carga automáticamente).

Los tests usan una base de datos Postgres real:
- en local, la de docker compose (puerto 5432),
- en el CI, el servicio Postgres que levanta GitHub Actions.
"""

import os
from contextlib import nullcontext

# Debe definirse antes de importar la app, porque app.db crea el engine al importarse.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://facturas:cambia-esta-contraseña@localhost:5432/facturas",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import engine, get_db  # noqa: E402
from app.dependencias import get_empresa_actual  # noqa: E402
from app.ia import ClienteFalso, get_cliente_ia  # noqa: E402
from app.main import app  # noqa: E402
from app.modelos import Empresa  # noqa: E402


@pytest.fixture
def cliente():
    """Cliente HTTP que llama a la API sin levantar un servidor."""
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def db(monkeypatch):
    """Sesión de BD para un test: todo lo que se guarde se deshace al terminar.

    Abre una transacción "de afuera" y la sesión trabaja dentro de ella. Los db.commit()
    del código pasan a ser savepoints, así que al final un solo rollback borra todo
    y cada test arranca con la base limpia.
    """
    conexion = engine.connect()
    transaccion = conexion.begin()
    sesion = Session(bind=conexion, join_transaction_mode="create_savepoint")

    app.dependency_overrides[get_db] = lambda: sesion  # la API usa esta misma sesión
    # Las tareas en segundo plano abren su propia sesión con SessionLocal(); en los tests
    # les damos esta misma (nullcontext evita que el "with" la cierre al terminar).
    monkeypatch.setattr("app.rutas.facturas.SessionLocal", lambda: nullcontext(sesion))
    yield sesion

    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture
def empresa(db):
    """La empresa del MVP, creada solo para el test (el rollback la borra)."""
    empresa = Empresa(nombre="Empresa de Prueba S.L.", nif="B00000000")
    db.add(empresa)
    db.flush()  # le pide a Postgres el id sin cerrar la transacción
    # La API usa esta empresa, aunque en tu base local exista la de la semilla
    app.dependency_overrides[get_empresa_actual] = lambda: empresa
    return empresa


@pytest.fixture(autouse=True)
def almacen_temporal(tmp_path, monkeypatch):
    """Los PDFs de los tests se guardan en una carpeta temporal, no en backend/almacen/."""
    monkeypatch.setenv("ALMACEN_DIR", str(tmp_path))
    get_settings.cache_clear()  # para que vuelva a leer la configuración
    yield tmp_path
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def ia_falsa():
    """Ningún test llama a Gemini: la API usa siempre este ClienteFalso.

    Un test puede cambiar lo que responde, p. ej.: ia_falsa.error = "429: cupo agotado".
    """
    falsa = ClienteFalso(respuesta='{"numero": "F-0001", "total": 121.00}')
    app.dependency_overrides[get_cliente_ia] = lambda: falsa
    return falsa
