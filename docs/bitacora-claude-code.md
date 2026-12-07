# Bitácora: cómo construyo este proyecto con Claude Code

Este proyecto tiene dos objetivos: resolver un problema real (registrar facturas de proveedores)
y aprender a trabajar con un agente de programación como Claude Code **con criterio**.
Aquí dejo registro, fase a fase, de cómo lo usé: qué le pedí, qué propuso, qué cambié,
qué problemas aparecieron y qué aprendí.

## Reglas con las que trabajo

- **Plan antes que código.** Cada fase empieza en modo plan: Claude propone, yo corrijo y apruebo.
- **Tests antes que implementación**, y el CI tiene que estar en verde antes de fusionar.
- **Leo cada diff.** Lo que no entiendo, lo pregunto antes de aceptarlo.
- **Una rama y un PR por fase.** `main` siempre funciona.
- **Reparto de trabajo:** delego la infraestructura y el código repetitivo; las reglas de negocio
  (validadores, modelos, máquina de estados, prompt de Gemini) las escribo yo con Claude como revisor.
- **Cada herramienta nueva, explicada:** le pedí a Claude que me explique para qué sirve cada
  herramienta y qué papel cumple en el proyecto en el momento de introducirla.

---

## Fase 0 — Preparación

**Objetivo:** un repo que arranca, con tests y CI, antes de escribir lógica de negocio.

### Cómo empezó
Partí de un documento de plan con las 6 fases, escrito antes en una conversación con Claude.
Le pedí que lo leyera y, en modo plan, propusiera cómo ejecutar la fase 0. Le pedí además que,
cada vez que apareciera una herramienta nueva, me explicara qué es y para qué sirve aquí.

### Qué hizo Claude (delegado)
| Paso | Resultado |
| --- | --- |
| Base del repo | Licencia, `.gitignore`, `.env.example`, README, `CLAUDE.md`, `docs/plan.md` |
| API | FastAPI con `GET /salud`; dependencias con uv |
| Docker | `Dockerfile` y `docker-compose.yml` con PostgreSQL |
| Base de datos | SQLAlchemy 2 + Alembic con la primera migración vacía; `/salud` comprueba la BD |
| Calidad | pytest, ruff y CI en GitHub Actions |
| Datos de prueba | Generador de 30 facturas PDF ficticias con su JSON de referencia |

En esta fase todo era infraestructura, así que lo delegué entero, según el reparto del plan.

### Herramientas nuevas que aprendí
- **uv**: gestor de dependencias y entornos de Python (sustituye a pip + venv, con `uv.lock`).
- **FastAPI / Pydantic / Uvicorn**: framework de la API, validación de datos y servidor.
- **Docker / Docker Compose**: empaquetar la app y levantar varios servicios con un comando.
- **SQLAlchemy / Alembic / psycopg**: ORM, migraciones versionadas y driver de Postgres.
- **pytest / ruff / GitHub Actions**: tests, linter y CI.
- **reportlab / Faker / PyMuPDF / Pillow**: crear PDFs, datos falsos, manipular PDFs e imágenes.
- **Git**: ramas, `fetch`, `checkout` y qué es un pull request.

### Problemas y cómo se resolvieron
- **Docker no podía descargar `uv` desde `ghcr.io`** en el entorno de Claude (red restringida).
  Claude cambió el Dockerfile para instalar uv con `pip` desde PyPI, que funciona en cualquier sitio.
- **Certificados del proxy:** dentro del entorno de Claude los contenedores no confiaban en el proxy.
  Lo resolvió con una copia temporal fuera del repo, sin ensuciar el Dockerfile del proyecto.
- **Aviso de deprecación** en el cliente de tests (`httpx`): lo cambió por `httpx2`.
- **Revisión visual de las facturas:** Claude renderizó varias como imagen, detectó cantidades
  poco realistas (9 informes de auditoría a 650 €) y una errata en direcciones, y las corrigió.
- **Verificación independiente:** un script aparte recalculó los 30 JSON y confirmó que cada
  factura tiene exactamente las incidencias que declara.
- **Permisos de GitHub:** al principio Claude podía leer el repo pero no subir cambios;
  hubo que instalar la Claude GitHub App en el repositorio.

### Qué revisé y cambié yo
_Pendiente: completar tras revisar el PR (preguntas que hice, cambios que pedí, qué entendí)._

### Lo que me llevo
_Pendiente: mi reflexión sobre la fase._
