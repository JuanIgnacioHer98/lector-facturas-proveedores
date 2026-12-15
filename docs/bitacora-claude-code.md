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

---

## Fase 1 — Extracción (MVP)

**Objetivo:** subir una factura desde la web, que Gemini la lea y que aparezca con proveedor,
fecha, líneas y total. **Cumplido.**

### Cómo se trabajó
Cambio de método respecto a la fase 0: el código de negocio lo escribo yo y Claude explica
(con ejemplos de una biblioteca: autores y libros) y revisa como en un PR. Claude puede escribir
infraestructura y tests. A mitad de fase el método se ajustó otra vez: cuando algo era
completamente nuevo, Claude mostraba la solución entera y yo tenía que explicarla con mis
palabras; las plantillas con huecos (`____`) funcionaron bien. Fueron 48 commits en la rama
`fase-1-extraccion`, con el CI en verde en cada push.

### Quién escribió qué
| Parte | Quién |
| --- | --- |
| Modelos SQLAlchemy, migraciones 0002 y 0003, script semilla | Yo, con revisión |
| Esquemas Pydantic (`FacturaExtraida`, `LineaExtraida`, `FacturaResumen`…) | Yo, con correcciones en la revisión |
| `POST /facturas` (validación, hash, duplicados, guardado, copia de datos y líneas) | Yo, paso a paso con revisión |
| `GET /facturas` | Yo |
| Tests de subida, 409, 400, archivo vacío, fallo de la IA, líneas, proveedor y lista | Yo, la mayoría con guía; el de 409 y el de fallo de la IA casi solo |
| Prompt de Gemini (`prompts.py`) | Claude, a petición mía |
| `ia.py` (cliente real con reintentos, cliente falso) y `conftest.py` (fixtures) | Claude (infraestructura) |
| `buscar_o_crear_proveedor` | Claude, a petición mía |
| `GET /facturas/{id}`, `POST /facturas/{id}/extraer`, procesado en segundo plano | Claude escribió el código; yo completé los tests con huecos y lo probé con Gemini real |
| Frontend completo (React + Vite) | Claude; yo lo integré y lo probé |
| `scripts/entorno.sh`, job de frontend en el CI, documentación de cierre | Claude |

### Herramientas nuevas que aprendí
- **Gemini (`google-genai`)**: llamada con el PDF y un esquema de salida (`response_schema`),
  `temperature=0`, límites diarios del nivel gratuito y diferencia entre errores 5xx y 429.
- **Pydantic v2**: `from_attributes`, `model_validate`, herencia entre esquemas.
- **SQLAlchemy 2**: `select().where()`, relaciones, `selectinload` y el problema N+1.
- **Alembic**: migraciones autogeneradas y la prueba de ida y vuelta (`upgrade`/`downgrade`).
- **pytest**: fixtures, rollback con savepoints, `monkeypatch`, `tmp_path`, `dependency_overrides`
  y un cliente falso para no gastar cupo de Gemini.
- **FastAPI**: `Depends`, parámetros de ruta, `HTTPException`, `BackgroundTasks`.
- **Terminal**: `curl -F` / `-X POST`, `python3 -m json.tool`, `docker compose exec db psql`,
  `export` y `source`, `ss -ltnp` y `kill -9`, Ctrl+C frente a Ctrl+Z.
- **Git**: `git status` y `git diff` antes de cada commit, `git pull`, push rechazado y rebase.
- **Frontend**: nvm, Node y npm; Vite (servidor de desarrollo y proxy); React (`useState`,
  `useEffect`, JSX, componentes y props); `fetch` y `FormData`; *polling*; oxlint; la consola
  del navegador para ver errores.

### Decisiones de diseño
- **Varias empresas en una sola base, separadas por `empresa_id`.** Lo cuestioné («¿no es un
  riesgo?», «¿no sobrecarga la base?»). Lo hicimos con números: una factura son unas 7 filas y
  pocos KB (el PDF va al disco, no a la base), y los índices por `empresa_id` mantienen las
  búsquedas rápidas. Contra el riesgo: el filtro en cada consulta, un test de aislamiento y, en
  un proyecto mayor, Row-Level Security de Postgres. A una factura ajena se responde **404 y no
  403**, para no confirmar que existe.
- **Campos opcionales en vez de inventar:** si la IA no lee un dato, se guarda vacío.
- **La IA propone y nada se corrige al extraer:** la factura 05 se leyó con su total mal sumado
  tal como estaba impreso; detectarlo es trabajo de la validación de la fase 2.
- **`extraer()` nunca lanza excepciones:** un fallo de Gemini deja la factura en
  `error_extraccion` y queda registrado en `extracciones`.
- **Reintentos solo ante 5xx** (Gemini saturado), nunca ante 429 (cupo agotado).
- **Lista blanca de estados** para reintentar: solo `pendiente` y `error_extraccion`.
- **Segundo plano:** la tarea abre su propia sesión y recibe el `id`, no el objeto, porque la
  sesión de la petición ya se cerró.
- **Frontend en JavaScript, no TypeScript**, para no sumar otra capa nueva; **proxy de Vite**
  para evitar CORS sin tocar el backend.

### Problemas y cómo se resolvieron
- **Dos 503 reales de Gemini** («alta demanda») dejaron dos facturas en `error_extraccion`.
  Aparecieron al probar la app con Gemini real. Claude señaló el hueco: al volver a subirlas daba
  409, así que **no había forma de recuperarlas**. Se resolvió con reintentos automáticos y con `POST /facturas/{id}/extraer`. Después se
  reintentó la factura 35 y coincidió campo por campo con su JSON de referencia.
- **Cupo diario de Gemini:** comparando con otro proyecto vi que `gemini-3.5-flash-lite` permite
  más llamadas al día que el modelo superior, y lo elegimos por eso.
- **Archivos sin guardar al hacer commit (al menos cuatro veces):** commits incompletos, un
  `conftest.py` que no se aplicaba y un import que ruff borró por «no usado». Solución: Auto Save
  en VS Code y `git status` antes de cada commit.
- **Código en el sitio equivocado:** líneas después de un `return`, un parámetro fuera de los
  paréntesis, un `IndentationError` al pegar y un bloque de React fuera del componente que dejó
  la página en blanco. Se encontró leyendo la última línea del error (o la consola del navegador).
- **Errores de concepto en la revisión:** `Empresa.id` (la columna) en vez de `empresa.id`
  (el valor), `numero: int` cuando un número de factura puede tener letras, y guardar el texto
  del error como estado de la factura.
- **Tests que fallaron a propósito:** al cambiar el comportamiento (de `pendiente` a `extraida`
  y luego a `procesando`) hubo que actualizar los tests. Entendí la diferencia entre un test roto
  y un test que refleja un cambio buscado.
- **Puerto 8000 ocupado:** procesos suspendidos con Ctrl+Z en vez de cerrados con Ctrl+C.
- **Node:** el de `apt` era viejo; se instaló con nvm y faltaba la librería `libatomic1`.
- **Push rechazado** porque Claude y yo subimos a la vez: se resolvió con un rebase.

### Qué revisé y cambié yo
- Escribí la mayor parte de `POST /facturas` y los esquemas, corrigiendo lo que salió en la revisión.
- Señalé que el modelo podía inventar datos aunque el prompt lo prohibiera.
- Cuestioné el diseño multiempresa (riesgo y carga) y propuse el «modo gestoría», que quedó
  anotado en el plan como ampliación posible.
- Probé cada paso con datos reales: `curl`, consultas a Postgres y comparación con los JSON
  de referencia.
- Pedí que Claude escribiera algunas partes cuando no podía avanzar. Queda registrado arriba.

### Evaluación de Claude (como docente)

> Escrita por Claude, con el mismo criterio que en la fase 0: crítica y sin suavizar.

**Revisión de los objetivos de la fase 0**
| Objetivo | Resultado |
| --- | --- |
| 1. Escribir él los modelos y los esquemas, con Claude como revisor | **Cumplido**, con errores de concepto corregidos en la revisión (`numero` como `int`, NIF obligatorios). |
| 2. Al menos un test por endpoint sin copiar uno existente | **Parcial.** Los de `POST /facturas` (409, fallo de la IA) los escribió casi solo. Los de `GET /facturas/{id}` y del reintento los dio Claude o fueron plantillas con huecos. |
| 3. Abrir él el PR con descripción propia | **Parcial.** Abrió y fusionó él el PR #2, pero la descripción la redactó Claude: no tenía ánimo de escribirla y prefirió eso a dejarla vacía. |
| 4. Explicar `Numeric(12, 2)` frente a `float`, y qué devuelve un PDF repetido | **Parcial.** El 409 lo demostró escribiendo el test. Lo de `Numeric` no se llegó a evaluar. |

**Puntos fuertes**
- **Criterio de producto.** Las mejores preguntas de la fase fueron suyas: la IA que inventa
  aunque se le diga que no, el riesgo y la carga de una base compartida, y «¿esto lo hace hoy un
  programador?». (El hueco del reintento tras los 503 lo señaló Claude, no él: en una primera
  versión de esta entrada se le atribuyó por error y él mismo lo corrigió.) Ese «¿y esto no trae problemas?» es lo más difícil de enseñar.
- **Constancia y método.** 48 commits pequeños, casi todos con mensajes descriptivos, y el CI
  en verde en cada push. Volvió al proyecto después de días sin tocarlo y retomó.
- **Primera mitad sólida.** El endpoint principal y los primeros tests los escribió él, paso a
  paso. Entendió conceptos que antes no tenía: `len()` mide y `==` compara, `null` es `None`, la
  diferencia entre una clase y su instancia.
- **Honestidad.** Dijo claramente cuándo una explicación no le servía. Eso obligó a cambiar el
  método y lo mejoró.

**A mejorar**
- **Dependencia en la segunda mitad.** El reintento, el segundo plano, los tests de `GET /{id}`
  y **todo el frontend** los escribió Claude, y él los pegó y probó. Pegar y probar no es
  escribir. Hoy probablemente no podría explicar sin ayuda `useEffect` o por qué la tarea en
  segundo plano abre su propia sesión. El riesgo es tener un portfolio que no puede defender.
- **Hábito de commit.** Commits incompletos por archivos sin guardar al menos cuatro veces, y un
  mensaje que describía más de lo que el commit contenía. Es fácil de corregir y no debería repetirse.
- **Modelo mental de bloques y alcance.** Los errores de código en el sitio equivocado comparten
  una causa: todavía no ve con claridad qué está dentro de qué (función, `if`, componente).
- **Lectura de errores.** Suele pegar el traceback entero antes de leer la última línea. En la
  fase mejoró (el `IndentationError` lo entendió enseguida), pero tiene que ser el primer paso.
- **Gestión del cansancio.** Cuando se satura, se bloquea y se frustra. Cortar a tiempo es parte
  del trabajo: rinden más dos sesiones cortas que una larga.

**Autocrítica del docente**
Al principio Claude sobrestimó lo que el autor podía deducir solo y a veces explicó de más
(analogías que confundían en lugar de aclarar, varias preguntas seguidas que se sentían como
exámenes). Funcionó mejor ir al ejemplo concreto con sus propios datos (la factura 35) y hacer
una sola pregunta por vez.

**Nota de la fase:** 6,5/10. Mejora clara respecto a la fase 0: ahora escribe código real y tiene
criterio para detectar problemas de diseño. No es más alta porque la segunda mitad de la fase
dependió mucho de código ajeno.

**Objetivos medibles para la fase 2**
1. Escribir él `validacion.py`: al menos 5 de las 10 reglas, cada una con su test, sin código
   pegado de Claude. Claude solo revisa.
2. Ningún commit incompleto: Auto Save activado y `git status` antes de cada commit.
3. Ante cada error, decir primero él qué línea falla y qué dice la última línea del mensaje,
   y proponer una causa en al menos la mitad de los casos.
4. Explicar sin ayuda: `useState` frente a una variable normal; por qué `procesar_factura` abre su
   propia sesión; por qué 404 y no 403; por qué `Numeric(12, 2)` y no `float`.
5. Abrir él los PR de la fase 1 y de la fase 2, con descripción propia.

### Lo que me llevo
-
