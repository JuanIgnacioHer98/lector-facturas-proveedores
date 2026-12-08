from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.modelos import Empresa


def get_empresa_actual(db: Annotated[Session, Depends(get_db)]) -> Empresa:
    # MVP: hay una sola empresa. En la fase 4, la del usuario que inició sesión.
    empresa = db.scalar(select(Empresa))
    if empresa is None:
        raise HTTPException(
            status_code=503, detail="No hay empresa configurada: ejecutá la semilla"
        )
    return empresa
