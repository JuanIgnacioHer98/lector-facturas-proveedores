from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modelos import EstadoFactura


class FacturaCreada(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # permite crearlo desde un objeto SQLAlchemy

    id: int
    estado: EstadoFactura
    hash_pdf: str


class LineaExtraida(BaseModel):
    concepto: str | None = None
    cantidad: Decimal | None = None
    precio_unitario: Decimal | None = None
    tipo_iva: Decimal | None = None
    importe: Decimal | None = None


class FacturaExtraida(BaseModel):
    proveedor_nombre: str | None = None
    proveedor_nif: str | None = None
    cliente_nif: str | None = None
    numero: str | None = None
    fecha_emision: date | None = None
    fecha_vencimiento: date | None = None
    lineas: list[LineaExtraida] = []
    base_imponible: Decimal | None = None
    cuota_iva: Decimal | None = None
    total: Decimal | None = None


class FacturaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # permite crearlo desde un objeto SQLAlchemy

    id: int
    estado: EstadoFactura
    numero: str | None = None
    fecha_emision: date | None = None
    total: Decimal | None = None
    creada_en: datetime
