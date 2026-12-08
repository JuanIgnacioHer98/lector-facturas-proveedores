"""Conexión a la base de datos con SQLAlchemy 2.

- `engine`: el objeto que sabe conectarse a Postgres (usa el driver psycopg por debajo).
- `SessionLocal`: fábrica de sesiones; una sesión es una "conversación" con la BD.
- `Base`: clase de la que heredarán los modelos (Empresa, Factura...) desde la fase 1.
  Alembic la usa para saber qué tablas deberían existir.
"""

from collections.abc import Iterator
from enum import StrEnum

from sqlalchemy import Enum, create_engine
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# pool_pre_ping: comprueba la conexión antes de usarla (evita errores tras reinicios de Postgres)
engine = create_engine(get_settings().database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    # Los StrEnum se guardan en Postgres por su valor ("pendiente"), no por su nombre ("PENDIENTE")
    type_annotation_map = {StrEnum: Enum(StrEnum, values_callable=lambda enum: [m.value for m in enum]),}


def get_db() -> Iterator[Session]:
    """Dependencia de FastAPI: abre una sesión por petición y la cierra al terminar."""
    with SessionLocal() as session:
        yield session
