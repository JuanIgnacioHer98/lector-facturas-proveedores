# lector-facturas-proveedores

Aplicación web para que una pyme deje de pasar a mano las facturas de sus proveedores.
La factura llega por email o se sube a mano, Gemini extrae los datos, el código comprueba
que todo cuadre y una persona solo revisa las dudosas y aprueba.

> **La IA propone, el código valida y una persona decide.**

Estado: **fase 0 — preparación** (repo, Docker, base de datos, tests y CI).

## Arrancar en local

Requisitos: Docker y Docker Compose.

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/salud
- Documentación interactiva: http://localhost:8000/docs

## Desarrollo sin Docker para la API

Levanta Postgres, carga el `.env` en la terminal (con `localhost` como host de la base) y deja la terminal en `backend/`:

```bash
source scripts/entorno.sh
uv run uvicorn app.main:app --reload
```

## Tests

```bash
source scripts/entorno.sh
uv sync
uv run pytest
```

## Facturas de prueba

`scripts/generar_facturas.py` genera 30 facturas PDF ficticias en `datos_prueba/facturas/`,
cada una con un JSON que contiene los valores correctos. Sirven para probar la extracción y
medir la precisión de la IA por campo.

## Cómo se construye: con Claude Code

Además del producto, este proyecto es un ejercicio para aprender a trabajar con un agente de
programación (Claude Code) con criterio: plan antes que código, tests antes que implementación,
revisión de cada diff y un PR por fase. Delego la infraestructura y el código repetitivo; las
reglas de negocio las escribo yo con Claude como revisor.

En la [bitácora](docs/bitacora-claude-code.md) registro, fase a fase, qué le pedí, qué propuso,
qué cambié, qué problemas aparecieron y qué aprendí.

## Fuera de alcance

Pagos, contabilidad completa, emitir facturas y cumplimiento fiscal. El sistema ayuda a
registrar facturas recibidas; no sustituye al programa contable.
