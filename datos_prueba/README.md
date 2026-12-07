# Facturas de prueba

30 facturas **ficticias** generadas con `uv run scripts/generar_facturas.py` (semilla fija:
volver a ejecutarlo produce los mismos archivos). Proveedores, cliente, NIF y direcciones son inventados.

Cada `factura_NN.pdf` va con su `factura_NN.json`:

- `datos`: exactamente lo que está impreso en el PDF (importes como texto, p. ej. `"399.30"`,
  para no perder precisión). Es la referencia del benchmark de extracción.
- `errores_esperados`: lo que debe detectar `validacion.py` (fase 2).
- `plantilla` y `escaneada`: cómo es el documento.

| Factura | Particularidad | Incidencia esperada |
| --- | --- | --- |
| 04, 11, 18, 24, 29 | Escaneadas: imagen torcida y con ruido, sin capa de texto | — |
| 05 | El total impreso no es base + IVA | `TOTAL_NO_CUADRA` |
| 09 | NIF del proveedor con el carácter de control mal | `NIF_INVALIDO` |
| 13 | La base imponible no es la suma de las líneas | `LINEAS_NO_CUADRAN` |
| 15 | No aparece el NIF del proveedor | `CAMPO_FALTANTE` |
| 17 | La cuota de IVA no corresponde a la base | `IVA_NO_CUADRA` |
| 21 | Copia reenviada de la 03 (mismo proveedor y número, otra plantilla) | `FACTURA_DUPLICADA` |
| 25 | Vencimiento anterior a la fecha de emisión | `FECHA_INCOHERENTE` (aviso) |
| 28 | Una línea con IVA al 7 % | `TIPO_IVA_DESCONOCIDO` (aviso) |

Plantillas: `clasica`, `moderna`, `minimal` (tipografía monoespaciada) y `compacta`
(etiquetas abreviadas: «Nº Fra.», «B. Imp.»…).
