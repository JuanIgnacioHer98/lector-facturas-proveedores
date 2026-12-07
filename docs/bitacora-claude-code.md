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
- Pregunté qué es un pull request y cómo traer y ver ramas en VS Code antes de revisar nada.
- Al leer el código reconocí que no podría haberlo escrito solo. Eso me llevó a **cambiar la forma
  de trabajar**: a partir de la fase 1 el código de negocio lo escribo yo y Claude lo revisa.
- Repasé con Claude `main.py`, `db.py` y `test_salud.py`, expliqué con mis palabras qué hace cada
  uno y respondí tres preguntas de comprobación.
- Propuse documentar en el repo cómo trabajo con Claude Code (esta bitácora) y que Claude evalúe
  mi trabajo de forma crítica en cada fase.

### Evaluación de Claude (como docente)

> Escrita por Claude a petición del autor, con el criterio de un tutor que observa cómo trabaja.
> Se mantiene sin suavizar a propósito.

**Contexto honesto:** en esta fase el autor no escribió código. Todo lo generó Claude. Era una
fase de configuración y el reparto estaba acordado, pero hay que decirlo claro: la fase 0
no demuestra todavía su capacidad de programar.

**Puntos fuertes**
- **Honestidad intelectual.** Dijo sin rodeos «no sé de dónde sale todo esto, no podría hacerlo
  solo». Es lo más valioso de la fase: muchos juniors aceptan el código generado sin admitir
  que no lo entienden.
- **Buen criterio al reaccionar.** No se quedó en la incomodidad: aceptó cambiar el método y
  asumir el código de negocio en las fases siguientes, aunque sea más lento.
- **Comprensión conceptual correcta.** Explicó bien el propósito de los tres archivos clave.
  En las preguntas de comprobación acertó la idea central de la inyección de dependencias
  (sin ella no se puede sustituir la sesión en los tests) y del test con sesión falsa.
- **Intuición técnica.** Para añadir la versión a `/salud` sugirió `app.version` y el `return`
  sin estar seguro: era exactamente la respuesta.
- **Visión de producto y de carrera.** La idea de documentar el uso de Claude Code y pedir una
  evaluación crítica fue suya, no de Claude.

**A mejorar**
- **Fundamentos de Git.** No conocía qué es un PR ni cómo traer una rama remota. Es básico para
  cualquier trabajo en equipo y debería dominarlo antes de terminar la fase 2.
- **Vocabulario técnico.** Describe bien las ideas, pero aún sin los términos (*mock*, inyección
  de dependencias, código de estado HTTP). En una entrevista, el término correcto marca la diferencia.
- **HTTP.** No tenía claro qué es el objeto `response` ni para qué sirve un código 503. Repasar
  métodos y códigos de estado HTTP antes de la fase 1, donde va a diseñar endpoints.
- **Revisión activa.** Revisó el código cuando Claude se lo propuso, no por iniciativa propia.
  Debería ser el primer paso de cada PR, no el último.
- **Dudas en el detalle.** Ante la pregunta sobre la versión dudó entre `return` y `try`. Falta
  practicar el flujo básico de una función con `try/except`, cosa que solo da escribir código.

**Nota de la fase:** 6/10. Base de partida honesta: entiende los conceptos y tiene buen criterio,
pero todavía depende de Claude para ejecutar. La fase 1 será la prueba real, porque el código de
negocio lo escribe él.

**Objetivos medibles para la fase 1**
1. Escribir él los modelos SQLAlchemy y el esquema Pydantic, con Claude solo como revisor.
2. Escribir al menos un test por endpoint sin copiar uno existente.
3. Abrir él el PR de la fase, con una descripción propia.
4. Responder sin ayuda: ¿por qué `Numeric(12, 2)` y no `float`? ¿qué devuelve `POST /facturas`
   si el PDF está repetido, y con qué código HTTP?

### Lo que me llevo
Todavía siento que estoy bastante "verde" en muchos aspectos, dado que este tipo de cosas no se suelen abordar en un entorno académico. Es evidente que la falta de experiencia trabajando con determinadas herramientas se nota, y que tampoco tengo algunos conceptos de programación lo suficientemente asentados. 
