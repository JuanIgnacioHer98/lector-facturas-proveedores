import hashlib
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from app.config import get_settings

router = APIRouter(prefix="/facturas", tags=["facturas"])

TAMANO_MAXIMO = 10 * 1024 * 1024  # 10 MB


@router.post("", status_code=201)
async def subir_factura(archivo: UploadFile) -> dict[str, str]:
    contenido = await archivo.read(TAMANO_MAXIMO + 1)  # los bytes del archivo

    # Comprobar si está vacío
    if not contenido:
        raise HTTPException(status_code=400, detail="El archivo está vacío")
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(status_code=413, detail="El pdf supera los 10 MB")
    if not contenido.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="El archivo no es un PDF")

    huella = hashlib.sha256(contenido).hexdigest()

    carpeta = Path(get_settings().almacen_dir)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{huella}.pdf"
    ruta.write_bytes(contenido)

    return {"nombre": archivo.filename or "sin_nombre", "hash": huella}
