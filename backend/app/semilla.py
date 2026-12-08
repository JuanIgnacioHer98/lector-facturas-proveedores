from sqlalchemy import select

from app.db import SessionLocal
from app.modelos import Empresa

NIF_EMPRESA = "B19985001"
NOMBRE_EMPRESA = "Talleres Ejemplo del Norte S.L."


def crear_empresa_inicial() -> None:
    with SessionLocal() as db:
        # db.scalar(select(...)) devuelve el primer resultado, o None si no hay
        empresa = db.scalar(select(Empresa).where(Empresa.nif == NIF_EMPRESA))
        if empresa is None:
            db.add(Empresa(nombre=NOMBRE_EMPRESA, nif=NIF_EMPRESA))
            db.commit()  # sin commit, no se guarda nada
            print("Empresa creada")
        else:
            print("La empresa ya existía")


# Solo se ejecuta si lanzás el archivo directamente, no si otro archivo lo importa
if __name__ == "__main__":
    crear_empresa_inicial()
