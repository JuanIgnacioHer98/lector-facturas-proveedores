import hashlib
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.db import SessionLocal, get_db
from app.dependencias import get_empresa_actual
from app.esquemas import FacturaCreada, FacturaDetalle, FacturaResumen
from app.ia import ClienteIA, ResultadoExtraccion, get_cliente_ia
from app.modelos import (
    Empresa,
    EstadoFactura,
    Extraccion,
    Factura,
    LineaFactura,
    OrigenFactura,
    Proveedor,
)

router = APIRouter(prefix="/facturas", tags=["facturas"])

TAMANO_MAXIMO = 10 * 1024 * 1024  # 10 MB


def buscar_o_crear_proveedor(db: Session, empresa: Empresa, nif: str, nombre: str) -> Proveedor:
    """Devuelve el proveedor de esta empresa con ese NIF; si no existe, lo crea como pendiente."""
    proveedor = db.scalar(
        select(Proveedor).where(Proveedor.empresa_id == empresa.id, Proveedor.nif == nif)
    )
    if proveedor is None:
        proveedor = Proveedor(empresa_id=empresa.id, nif=nif, nombre=nombre)
        db.add(proveedor)
    return proveedor


def aplicar_extraccion(
    db: Session, empresa: Empresa, factura: Factura, resultado: ResultadoExtraccion
) -> None:
    """Vuelca en la factura lo que leyó la IA (o marca el error) y guarda el intento."""
    if resultado.datos is not None:
        factura.estado = EstadoFactura.EXTRAIDA
        factura.numero = resultado.datos.numero
        factura.fecha_emision = resultado.datos.fecha_emision
        factura.fecha_vencimiento = resultado.datos.fecha_vencimiento
        factura.base_imponible = resultado.datos.base_imponible
        factura.cuota_iva = resultado.datos.cuota_iva
        factura.total = resultado.datos.total

        for linea in resultado.datos.lineas:
            factura.lineas.append(
                LineaFactura(
                    concepto=linea.concepto,
                    cantidad=linea.cantidad,
                    precio_unitario=linea.precio_unitario,
                    tipo_iva=linea.tipo_iva,
                    importe=linea.importe,
                )
            )
        nif = resultado.datos.proveedor_nif
        nombre = resultado.datos.proveedor_nombre
        if nif and nombre and len(nif) == 9:
            factura.proveedor = buscar_o_crear_proveedor(db, empresa, nif, nombre)
    else:
        factura.estado = EstadoFactura.ERROR_EXTRACCION

    extraccion = Extraccion(
        factura=factura,
        modelo=resultado.modelo,
        json_ia=resultado.json_ia,
        duracion_ms=resultado.duracion_ms,
        error=resultado.error,
    )
    db.add(extraccion)


def procesar_factura(factura_id: int, ia: ClienteIA) -> None:
    """Tarea en segundo plano: lee con la IA el PDF guardado y guarda el resultado.

    Abre su propia sesión: la de la petición ya se cerró cuando esto se ejecuta.
    """
    with SessionLocal() as db:
        factura = db.get(Factura, factura_id)
        contenido = Path(factura.ruta_pdf).read_bytes()
        resultado = ia.extraer(contenido)
        aplicar_extraccion(db, factura.empresa, factura, resultado)
        db.commit()


@router.post("", status_code=201)
def subir_factura(
    archivo: UploadFile,
    db: Annotated[Session, Depends(get_db)],
    # la clase se declara acá; abajo uso empresa.campo
    empresa: Annotated[Empresa, Depends(get_empresa_actual)],
    ia: Annotated[ClienteIA, Depends(get_cliente_ia)],
    tareas: BackgroundTasks,
) -> FacturaCreada:
    contenido = archivo.file.read(TAMANO_MAXIMO + 1)  # los bytes del archivo

    # Comprobar si está vacío
    if not contenido:
        raise HTTPException(status_code=400, detail="El archivo está vacío")
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(status_code=413, detail="El pdf supera los 10 MB")
    if not contenido.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="El archivo no es un PDF")

    huella = hashlib.sha256(contenido).hexdigest()

    # ¿Esta empresa ya subió este mismo PDF?
    existente = db.scalar(
        select(Factura).where(Factura.empresa_id == empresa.id, Factura.hash_pdf == huella)
    )
    if existente is not None:
        raise HTTPException(status_code=409, detail="Esta factura ya fue subida")

    carpeta = Path(get_settings().almacen_dir)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{huella}.pdf"
    ruta.write_bytes(contenido)

    factura = Factura(
        empresa_id=empresa.id,
        hash_pdf=huella,
        ruta_pdf=str(ruta),
        origen=OrigenFactura.WEB,
        estado=EstadoFactura.PROCESANDO,
    )

    db.add(factura)
    db.commit()
    db.refresh(factura)

    # Se ejecuta DESPUÉS de enviar la respuesta: el usuario no espera a Gemini
    tareas.add_task(procesar_factura, factura.id, ia)

    return FacturaCreada.model_validate(factura)


@router.get("")
def listar_facturas(
    db: Annotated[Session, Depends(get_db)],
    empresa: Annotated[Empresa, Depends(get_empresa_actual)],
) -> list[FacturaResumen]:
    facturas = db.scalars(
        select(Factura).where(Factura.empresa_id == empresa.id).order_by(Factura.creada_en.desc())
    ).all()

    resumenes = []
    for factura in facturas:
        resumenes.append(FacturaResumen.model_validate(factura))
    return resumenes


@router.get("/{factura_id}")
def ver_factura(
    factura_id: int,
    db: Annotated[Session, Depends(get_db)],
    empresa: Annotated[Empresa, Depends(get_empresa_actual)],
) -> FacturaDetalle:
    factura = db.scalar(
        select(Factura)
        .where(Factura.id == factura_id, Factura.empresa_id == empresa.id)
        .options(selectinload(Factura.lineas), selectinload(Factura.proveedor))
    )
    if factura is None:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return FacturaDetalle.model_validate(factura)


@router.post("/{factura_id}/extraer")
def reintentar_extraccion(
    factura_id: int,
    db: Annotated[Session, Depends(get_db)],
    empresa: Annotated[Empresa, Depends(get_empresa_actual)],
    ia: Annotated[ClienteIA, Depends(get_cliente_ia)],
) -> FacturaDetalle:
    """Vuelve a mandar a la IA el PDF ya guardado de una factura que no se pudo leer."""
    factura = db.scalar(
        select(Factura).where(Factura.id == factura_id, Factura.empresa_id == empresa.id)
    )
    if factura is None:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if factura.estado not in (EstadoFactura.PENDIENTE, EstadoFactura.ERROR_EXTRACCION):
        raise HTTPException(
            status_code=409, detail="Solo se puede reintentar una factura pendiente o con error"
        )

    contenido = Path(factura.ruta_pdf).read_bytes()
    resultado = ia.extraer(contenido)
    aplicar_extraccion(db, empresa, factura, resultado)

    db.commit()
    db.refresh(factura)
    return FacturaDetalle.model_validate(factura)
