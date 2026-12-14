# Plan del proyecto

Versión de trabajo para Claude Code. El documento completo (stack, despliegue, riesgos y fuentes)
está en el doc «Plan de ejecución: procesado automático de facturas de proveedores».

**Fase actual: 1 — Extracción (terminada, pendiente de PR)**

## Modelo de datos

Importes siempre en `Numeric(12, 2)`, nunca `float`.

| Tabla | Campos clave | Fase |
| --- | --- | --- |
| `empresas` | nombre, NIF | MVP |
| `proveedores` | empresa, NIF, nombre, estado (verificado o pendiente); único por empresa y NIF | MVP |
| `facturas` | empresa, proveedor, estado, número, fechas, base, IVA, total, hash del PDF, ruta del PDF, origen (web o email) | MVP |
| `lineas_factura` | factura, concepto, cantidad, precio unitario, tipo de IVA, importe | MVP |
| `extracciones` | factura, modelo usado, JSON devuelto por la IA, duración; nunca se modifica | MVP |
| `incidencias_validacion` | factura, código, campo, mensaje, gravedad (error o aviso) | Fase 2 |
| `usuarios` | empresa, email, hash de contraseña, rol (revisor o aprobador) | Fase 4 |
| `eventos_factura` | factura, usuario, tipo (cambio de estado o corrección), campo, valor anterior y nuevo | Fase 4 |

## Validaciones que hace el código

| Código | Regla | Gravedad |
| --- | --- | --- |
| `NIF_INVALIDO` | El NIF o CIF del proveedor no pasa la comprobación del dígito de control | Error |
| `LINEAS_NO_CUADRAN` | La suma de las líneas no coincide con la base imponible (tolerancia 0,01 €) | Error |
| `IVA_NO_CUADRA` | Base por tipo de IVA no coincide con la cuota declarada | Error |
| `TIPO_IVA_DESCONOCIDO` | El tipo no es 0, 4, 10 o 21 % | Aviso |
| `TOTAL_NO_CUADRA` | Base más IVA no coincide con el total | Error |
| `FACTURA_DUPLICADA` | Ya existe una factura de ese proveedor con ese número | Error |
| `PDF_REPETIDO` | El mismo PDF ya se subió (mismo hash) | Se rechaza al subir |
| `FECHA_INCOHERENTE` | Fecha futura o vencimiento anterior a la emisión | Aviso |
| `PROVEEDOR_NUEVO` | El NIF no está en el maestro de proveedores | Aviso |
| `CAMPO_FALTANTE` | Falta número, fecha, NIF o total | Error |

Sin errores → *validada*; con al menos un error → *requiere revisión*. Los avisos no bloquean.

## Fases

### Fase 0. Preparación
- [x] Repo con licencia, `.gitignore`, `.env.example` y `CLAUDE.md`
- [x] `docker-compose.yml` con PostgreSQL y la API FastAPI con `/salud`
- [x] SQLAlchemy y Alembic configurados, con la primera migración vacía
- [x] pytest y GitHub Actions en cada push
- [x] Script que genera 30 facturas PDF ficticias (formatos variados, alguna escaneada y torcida, algunas con errores a propósito) + JSON con los valores correctos

**Terminado cuando:** `docker compose up` levanta la API y Postgres, y el CI está en verde.

### Fase 1. Extracción (MVP)
- [x] Tablas `empresas`, `proveedores`, `facturas`, `lineas_factura`, `extracciones` + migración
- [x] `POST /facturas`: recibe el PDF, calcula su hash, rechaza repetidos, lo guarda en disco
- [x] `ia.py`, única puerta a Gemini: PDF + esquema de salida, respuesta validada con Pydantic
- [x] Cliente falso de Gemini para los tests
- [x] Procesado con `BackgroundTasks` de FastAPI
- [x] `GET /facturas` y `GET /facturas/{id}`
- [x] Frontend mínimo en React: subir un PDF y ver la lista

Añadido durante la fase (no estaba en el plan):
- [x] `POST /facturas/{id}/extraer`: reintenta la extracción con el PDF ya guardado (surgió de dos 503 reales de Gemini)
- [x] Reintentos automáticos ante errores 5xx de Gemini (esperas de 3 y 10 s; nunca ante 429)
- [x] Proveedor buscado por NIF o creado como pendiente al extraer (adelanto de la fase 2)
- [x] Detalle de factura en el frontend y actualización automática mientras hay facturas procesando
- [x] `scripts/entorno.sh` para preparar la terminal en un comando, y job de frontend en el CI

**Terminado cuando:** subes una factura de prueba desde la web y aparece con proveedor, fecha, líneas y total. ✅

### Fase 2. Validación y revisión
- [ ] `validacion.py` con las reglas de la tabla y tests de cada regla
- [ ] Tabla `incidencias_validacion`
- [ ] Máquina de estados: una sola función que cambia el estado y rechaza transiciones no permitidas
- [ ] Maestro de proveedores: asociar por NIF o crear como pendiente (la asociación básica ya existe desde la fase 1)
- [ ] `PATCH /facturas/{id}` (vuelve a validar al guardar)
- [ ] `POST /facturas/{id}/aprobar` y `/rechazar`
- [ ] Bandeja de pendientes y vista de revisión (PDF + campos editables + incidencias)
- [ ] Script de benchmark: % de acierto por campo con las 30 facturas de prueba

**Terminado cuando:** las facturas con errores a propósito acaban en *requiere revisión* con la incidencia correcta, y las buenas en *validada*.

### Fase 3. Cola, ficheros y n8n
- [ ] Celery + Redis: la API encola y el worker procesa
- [ ] Reintentos con espera creciente ante 429 de Gemini, y cupo diario propio
- [ ] PDFs en MinIO
- [ ] Endpoint de entrada para n8n protegido con API key
- [ ] Flujo n8n: buzón IMAP → adjuntos PDF → API
- [ ] Webhooks salientes firmados con HMAC + flujo n8n de avisos (Telegram o email)
- [ ] Flujos de n8n exportados en `n8n/`

**Terminado cuando:** envías un email con una factura y, sin tocar nada, aparece en la bandeja y te llega un aviso.

### Fase 4. Usuarios, auditoría y métricas
- [ ] `usuarios`, login JWT, roles revisor y aprobador
- [ ] Solo el aprobador aprueba (con tests)
- [ ] `eventos_factura` con historial visible
- [ ] Dashboard de gasto por proveedor y mes, y precisión de la IA por campo
- [ ] Exportación CSV de facturas aprobadas
- [ ] Resumen semanal por email con n8n

**Terminado cuando:** dos usuarios con roles distintos completan el ciclo de una factura y queda registrado.

### Fase 5. Despliegue y presentación
- [ ] VM con Docker Compose, Caddy y HTTPS
- [ ] Modo demo: usuario de prueba, facturas precargadas, límite de subidas, aviso de no subir facturas reales
- [ ] README con capturas, GIF, diagrama, decisiones y benchmark
- [ ] Sección que enlaza con *facturacion-por-voz*
- [ ] Publicación en LinkedIn

**Terminado cuando:** la URL pública funciona desde el móvil de otra persona.

## Limitaciones conocidas

- **Facturas trabadas en `procesando`:** si la API se reinicia mientras una tarea de
  `BackgroundTasks` está en marcha, la tarea se pierde y la factura queda en `procesando`.
  `POST /facturas/{id}/extraer` no la acepta (solo reintenta `pendiente` y `error_extraccion`),
  y el frontend sigue consultando la lista cada 3 s. Lo resuelve la cola de la fase 3.
- **Sin login:** la empresa actual es siempre la primera de la base (`get_empresa_actual`).
  Todas las consultas ya filtran por empresa; en la fase 4 la decidirá el usuario autenticado.

## Posibles ampliaciones

- **Modo gestoría:** un mismo usuario con acceso a varias empresas (por ejemplo, una asesoría
  que lleva las facturas de sus clientes) y un selector de empresa. El modelo ya separa los datos
  por `empresa_id`; haría falta una relación usuario-empresa (fase 4) y cambiar solo
  `get_empresa_actual`.
