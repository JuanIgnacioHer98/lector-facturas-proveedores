from sqlalchemy.exc import OperationalError

from app.db import get_db
from app.main import app


def test_salud_responde_ok_con_la_bd_disponible(cliente):
    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "bd": "ok"}


def test_salud_devuelve_503_si_la_bd_no_responde(cliente):
    class SesionRota:
        """Sesión falsa que simula que Postgres está caído."""

        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("conexión rechazada"))

    # Sustituimos la dependencia real por la falsa solo en este test
    app.dependency_overrides[get_db] = lambda: SesionRota()

    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 503
    assert respuesta.json() == {"estado": "ok", "bd": "error"}
