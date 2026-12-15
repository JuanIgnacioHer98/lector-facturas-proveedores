from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Empresa(Base):
    __tablename__ = "empresas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    nif: Mapped[str] = mapped_column(String(9), unique=True, nullable=False)

    proveedores: Mapped[list["Proveedor"]] = relationship(back_populates="empresa")
    facturas: Mapped[list["Factura"]] = relationship(back_populates="empresa")


# Clase para definir estado del proveedor de manera que sean las únicas opciones posibles
class EstadoProveedor(StrEnum):
    PENDIENTE = "pendiente"
    VERIFICADO = "verificado"
    # BLOQUEADO = "bloqueado"   <- si algún día hace falta, se agrega aquí


class Proveedor(Base):
    __tablename__ = "proveedores"
    __table_args__ = (UniqueConstraint("empresa_id", "nif"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"), index=True)
    nif: Mapped[str] = mapped_column(String(9))
    nombre: Mapped[str] = mapped_column(String(200))
    estado: Mapped[EstadoProveedor] = mapped_column(default=EstadoProveedor.PENDIENTE)

    empresa: Mapped["Empresa"] = relationship(back_populates="proveedores")
    facturas: Mapped[list["Factura"]] = relationship(back_populates="proveedor")


# Clase para definir estado de la factura de manera que sean las únicas opciones posibles
class EstadoFactura(StrEnum):
    PENDIENTE = "pendiente"
    PROCESANDO = "procesando"
    EXTRAIDA = "extraida"
    ERROR_EXTRACCION = "error_extraccion"


# Clase para definir origen de la factura
class OrigenFactura(StrEnum):
    WEB = "web"
    EMAIL = "email"


class Factura(Base):
    __tablename__ = "facturas"
    # Para que una misma empresa no se suba el mismo PDF dos veces.
    __table_args__ = (UniqueConstraint("empresa_id", "hash_pdf"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"), index=True)
    proveedor_id: Mapped[int | None] = mapped_column(ForeignKey("proveedores.id"), index=True)
    estado: Mapped[EstadoFactura] = mapped_column(default=EstadoFactura.PENDIENTE)
    numero: Mapped[str | None] = mapped_column(String(50))
    fecha_emision: Mapped[date | None]
    fecha_vencimiento: Mapped[date | None]
    base_imponible: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    cuota_iva: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    total: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    hash_pdf: Mapped[str] = mapped_column(String(64))
    ruta_pdf: Mapped[str] = mapped_column(String(500))
    origen: Mapped[OrigenFactura] = mapped_column(default=OrigenFactura.WEB)
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())

    empresa: Mapped["Empresa"] = relationship(back_populates="facturas")
    proveedor: Mapped["Proveedor | None"] = relationship(back_populates="facturas")
    lineas: Mapped[list["LineaFactura"]] = relationship(back_populates="factura")
    extracciones: Mapped[list["Extraccion"]] = relationship(back_populates="factura")


class LineaFactura(Base):
    __tablename__ = "lineas_factura"

    id: Mapped[int] = mapped_column(primary_key=True)
    factura_id: Mapped[int] = mapped_column(ForeignKey("facturas.id"), index=True)
    concepto: Mapped[str | None] = mapped_column(String(200))
    cantidad: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    precio_unitario: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    tipo_iva: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    importe: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    factura: Mapped["Factura"] = relationship(back_populates="lineas")


class Extraccion(Base):
    __tablename__ = "extracciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    factura_id: Mapped[int] = mapped_column(ForeignKey("facturas.id"), index=True)
    modelo: Mapped[str] = mapped_column(String(100))
    json_ia: Mapped[dict | None] = mapped_column(JSONB)
    duracion_ms: Mapped[int]
    creada_en: Mapped[datetime] = mapped_column(server_default=func.now())
    error: Mapped[str | None] = mapped_column(Text)

    factura: Mapped["Factura"] = relationship(back_populates="extracciones")
