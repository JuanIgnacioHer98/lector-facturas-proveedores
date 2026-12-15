from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modelos import EstadoFactura, EstadoProveedor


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


class LineaDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    concepto: str | None
    cantidad: Decimal | None
    precio_unitario: Decimal | None
    tipo_iva: Decimal | None
    importe: Decimal | None


class ProveedorResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nif: str
    nombre: str
    estado: EstadoProveedor


class FacturaDetalle(FacturaResumen):
    fecha_vencimiento: date | None
    base_imponible: Decimal | None
    cuota_iva: Decimal | None
    proveedor: ProveedorResumen | None
    lineas: list[LineaDetalle]
