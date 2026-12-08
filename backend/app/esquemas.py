from pydantic import BaseModel, ConfigDict

from app.modelos import EstadoFactura


class FacturaCreada(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # permite crearlo desde un objeto SQLAlchemy

    id: int
    estado: EstadoFactura
    hash_pdf: str
