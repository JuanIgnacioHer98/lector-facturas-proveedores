# lector-facturas-proveedores

Web para registrar facturas de proveedores de una pyme: la factura llega (email o subida),
Gemini extrae los datos, el backend valida y una persona revisa y aprueba.
Proyecto de portfolio: el autor (junior) tiene que poder explicar cada línea en una entrevista.

## Principio de diseño
La IA propone, el código valida y una persona decide. Ninguna regla de negocio depende de la IA:
totales, IVA, NIF y duplicados los comprueba el código.

## Estructura
- `backend/`: FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL. Gestor de dependencias: uv.
- `scripts/`: utilidades (p. ej. el generador de facturas ficticias).
- `datos_prueba/facturas/`: PDFs ficticios + JSON con los valores correctos.
- `docs/plan.md`: plan del proyecto por fases.
- n8n solo conecta con el exterior (correo de entrada, avisos). Nada de lógica de negocio en n8n.

## Reglas fijas
- Importes siempre `Decimal` / `Numeric(12, 2)`, nunca `float`.
- Toda llamada a Gemini pasa por un único módulo (`ia.py`, fase 1). Los tests nunca llaman a Gemini: usan un cliente falso.
- Cambios de esquema solo con migraciones de Alembic.
- Los cambios de estado de una factura pasan por una única función (fase 2).
- Código, nombres de tablas y mensajes en español.
- Cada fase en su rama (`fase-N-...`), commits pequeños, PR hacia `main` con el CI en verde.
- Antes de escribir código de una fase: plan primero, luego tests, luego implementación.
- Explicar al autor para qué sirve cada herramienta nueva cuando se introduce.
- Al cerrar cada fase, proponer su entrada en `docs/bitacora-claude-code.md` (qué se pidió,
  qué se hizo, problemas, herramientas nuevas) y dejar las secciones personales del autor
  marcadas como pendientes para que las escriba él.
- Incluir en cada entrada una «Evaluación de Claude (como docente)»: crítica y sin suavizar,
  con puntos fuertes, a mejorar, nota y objetivos medibles para la fase siguiente. Revisar si
  se cumplieron los objetivos de la fase anterior.
- El autor está aprendiendo: en el código de negocio, explicar y revisar, no escribirlo por él.

## Comandos
```bash
docker compose up --build                 # levantar API + Postgres
source scripts/entorno.sh                 # Postgres + variables del .env en la terminal, y cd backend
cd backend && uv run pytest               # tests
cd backend && uv run ruff check .         # lint
cd backend && uv run alembic upgrade head # aplicar migraciones
```
