from sqlalchemy.orm import configure_mappers

from app import modelos  # noqa: F401  (se importa para que SQLAlchemy registre los modelos)


def test_los_modelos_y_sus_relaciones_son_validos():
    # Revisa todas las clases: que las relaciones existan y que los back_populates se crucen bien.
    # Si algo está mal, lanza una excepción y pytest marca el test en rojo.
    configure_mappers()
