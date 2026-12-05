# Fase 4 — Ingeniería de Software Moderna, Bases de Datos y Full-Stack ★ HITO EMPLEABLE

| | |
|---|---|
| **Duración** | 4–5 meses (≈ 18–20 semanas a 20–25 h/semana; el campus suma **430 h** en 9 módulos) |
| **Referentes** | MIT 6.031 (*Software Construction*) · CMU 15-445 (*Database Systems*) · *Full Stack Open* (Univ. de Helsinki) · *Google Engineering Practices* · *A Philosophy of Software Design* (Ousterhout) · *Refactoring* (Fowler) |
| **Lenguajes** | **Python 3** (laboratorios verificables en cualquier máquina) · **SQL** (SQLite en los labs, **PostgreSQL** en el proyecto) · **TypeScript** (frontend) |
| **Herramientas** | Git/GitHub, PostgreSQL (`psql`, `EXPLAIN ANALYZE`), Docker (para la BD), Node.js LTS + npm, VS Code, `curl`/Postman/Bruno, Redis (opcional), Playwright (opcional), GitHub Actions |
| **Proyecto** | **Plataforma SaaS full-stack en producción** (multi-usuario, roles, BD optimizada, webhooks de pago simulados, > 80 % de cobertura en lo crítico, HTTPS) |
| **Laboratorios** | `ejercicios/fase_04/` (6 retos, **345 tests**: patrones/SOLID, SQL, internos de BD, framework REST, seguridad, caché + pagos + multi-tenancy) |
| **Prerrequisito** | Fases 1–3: algoritmos y estructuras, Big O, tests, Git, concurrencia, HTTP/TCP, terminal |

> **Por qué es el hito de empleabilidad.** Al terminar esta fase puedes construir, probar, asegurar y desplegar un producto web completo con base de datos: es exactamente lo que se pide a un perfil *Junior/Mid*. Las Fases 5 y 6 te llevan de ahí a *Senior*; esta te hace **contratable**.

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. **Diseñar código mantenible:** medir acoplamiento y cohesión, aplicar SOLID y los patrones clásicos (Strategy, Observer, Factory, Repository, Adapter, Decorator) *cuando aportan* y refactorizar bajo la red de seguridad de los tests.
2. **Escribir SQL avanzado** (JOIN, agregaciones, CTE recursivas, *window functions*), modelar en 3FN/BCNF y evolucionar un esquema con **migraciones** versionadas y atómicas.
3. **Explicar cómo funciona una base de datos por dentro:** páginas, árbol B, planes de ejecución, ACID, niveles de aislamiento, MVCC y anomalías (*dirty read*, *non-repeatable read*, *phantom*, *write skew*).
4. **Elegir y usar NoSQL y caché** con criterio (documentos, clave-valor, Redis): *cache-aside*, TTL, invalidación, estampida de caché, límites de tasa y locks.
5. **Diseñar APIs REST** correctas: recursos, verbos, códigos de estado, errores uniformes, validación, paginación por cursor, versionado, **idempotencia**, ETag y documentación OpenAPI; conocer cuándo GraphQL tiene sentido.
6. **Asegurar una aplicación web** contra el OWASP Top 10: contraseñas, sesiones, JWT, OAuth 2.0/OIDC, RBAC, XSS, CSRF, inyección SQL, *open redirect*, *path traversal*, fuga de secretos y 2FA (TOTP).
7. **Construir un frontend moderno** con TypeScript y componentes, gestionar estado y *data fetching*, y cuidar accesibilidad (WCAG) y rendimiento web.
8. **Probar con método:** pirámide de tests, TDD, *fakes* frente a *mocks*, tests de integración con BD real, E2E con Playwright y cobertura **útil** (no "porcentaje por porcentaje").
9. **Entregar un producto:** integrar pagos con **webhooks seguros e idempotentes**, aislar datos por *tenant*, automatizar con CI y desplegar con HTTPS.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo | Laboratorios |
|---|---|---|---|---|
| 1 | Código mantenible y testing: SOLID, patrones, refactoring, TDD | 1–3 | [modulo_01.md](modulo_01.md) | Lab 1 |
| 2 | Bases de datos: SQL avanzado, modelado, índices, transacciones, NoSQL y caché | 4–9 | [modulo_02.md](modulo_02.md) | Labs 2 y 3 |
| 3 | Backend: APIs REST/GraphQL, autenticación y seguridad OWASP | 10–13 | [modulo_03.md](modulo_03.md) | Labs 4 y 5 |
| 4 | Frontend moderno y **Proyecto SaaS Full-Stack** | 14–18(+2) | [modulo_04.md](modulo_04.md) | Lab 6 + proyecto |

> **Correspondencia con `index.html`:** los 9 módulos del campus se agrupan así: *Clean Code, SOLID, refactorización y patrones* + *Testing: pirámide, TDD y E2E* → módulo 1; *SQL avanzado y modelado relacional* + *Internos de BD: índices, ACID y aislamiento* + *NoSQL, caché y mensajería básica* → módulo 2; *APIs REST/GraphQL, OpenAPI y backend* + *Autenticación, autorización y seguridad OWASP* → módulo 3; *Frontend moderno: TypeScript, componentes y accesibilidad* + *Proyecto SaaS Full-Stack en producción* → módulo 4. Marca cada casilla del campus cuando completes su tema.

> **Alcance honesto de lo verificado.** Los **seis laboratorios son Python de biblioteca estándar** y sus 345 tests se ejecutaron en verde contra una solución de referencia (con repeticiones para las pruebas con hilos). Los fragmentos de **TypeScript, React, Playwright, GraphQL, PostgreSQL específico** (`EXPLAIN ANALYZE`, RLS, `FOR UPDATE`) y Docker que aparecen en los módulos son material de estudio y **no se ejecutaron en el entorno donde se construyó esta academia** (solo había Python y SQLite): cada fragmento no verificado está marcado con ⚠️. Ejecútalos tú en tu máquina y trata cualquier discrepancia como un hallazgo valioso, no como un error de la guía.

## 3. Temas obligatorios
- **Diseño:** acoplamiento y cohesión, SOLID, módulos profundos, DRY frente a abstracción prematura, Strategy, Observer, Factory/Registro, Repository, Adapter, Decorator, Result/errores como valores, inyección de dependencias, *code smells* y refactorización (Extract Method, Replace Conditional with Polymorphism, Introduce Parameter Object), *Software Engineering at Google* (revisión de código, tamaño de cambios).
- **Testing:** pirámide, tests unitarios/integración/E2E, TDD (rojo-verde-refactor), dobles (dummy, stub, spy, mock, **fake**), pruebas basadas en propiedades y *fuzzing*, cobertura de líneas/ramas y por qué no basta, *mutation testing* (concepto), tests deterministas (reloj y aleatoriedad inyectables).
- **SQL y modelado:** `SELECT` completo, `JOIN` (inner/left/anti), `GROUP BY`/`HAVING`, subconsultas correlacionadas, `EXISTS`, CTE y `WITH RECURSIVE`, funciones de ventana (`ROW_NUMBER`, `RANK`, `DENSE_RANK`, `LAG`, `SUM() OVER`), `NULL` y lógica de tres valores, normalización 1FN → BCNF, desnormalización consciente, claves, restricciones, migraciones.
- **Internos de BD:** páginas, árbol B/B+, índices (compuestos, parciales, cubrientes, *sargability*), planes (`EXPLAIN`/`EXPLAIN ANALYZE`, *seq scan* frente a *index scan*), ACID, WAL, aislamiento (READ COMMITTED, REPEATABLE READ, SNAPSHOT, SERIALIZABLE), MVCC, bloqueos (*row locks*, `SELECT ... FOR UPDATE`), *deadlocks* de BD, bloqueo optimista, problema N+1, *connection pooling*.
- **NoSQL y caché:** documentos, clave-valor, columnar, grafos, teorema CAP (intuición), Redis (cadenas, hashes, listas, TTL, `INCR`, `SET NX`), *cache-aside*/*write-through*, caché negativa, estampida, invalidación, limitadores de tasa y locks distribuidos.
- **APIs:** REST (recursos, verbos, códigos, HATEOAS como idea), JSON, errores uniformes (RFC 9457 *Problem Details* como referencia), validación, paginación (offset frente a cursor), filtrado, versionado, idempotencia (`Idempotency-Key`), ETag/`If-None-Match`, `429`/`Retry-After`, OpenAPI 3, GraphQL (esquema, resolvers, N+1, *dataloader*), WSGI/ASGI.
- **Seguridad:** OWASP Top 10, hash de contraseñas (PBKDF2/bcrypt/scrypt/Argon2), sesiones y cookies (`HttpOnly`, `Secure`, `SameSite`), JWT (peligros), OAuth 2.0 (código con PKCE) y OIDC, RBAC/ABAC, XSS, CSRF, inyección, SSRF (concepto), *open redirect*, *path traversal*, cabeceras de seguridad, secretos, 2FA/TOTP, modelado de amenazas.
- **Frontend:** TypeScript (tipos, genéricos, uniones discriminadas), componentes, estado local/global, *data fetching* y caché de servidor, formularios, enrutamiento, accesibilidad (HTML semántico, ARIA, foco, contraste), Core Web Vitals, *code splitting*.
- **Entrega:** variables de entorno y 12-factor, CI con GitHub Actions, contenedores para la BD, HTTPS (Let's Encrypt), migraciones en el despliegue, *health checks*, registros estructurados.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Refactorizar un `if/elif` de 10 ramas a Strategy/Registro sin tocar el código cliente, con tests verdes antes y después (Lab 1).
- [ ] Escribir una funcionalidad con TDD y explicar por qué un *fake* en memoria es mejor que un *mock* con expectativas de llamadas.
- [ ] Resolver con SQL "top-N por grupo", "acumulado", "jerarquía" y "días desde el evento anterior" y comprobarlo contra un cálculo en Python (Lab 2).
- [ ] Normalizar una tabla plana a 3FN con restricciones y **migrar los datos sin perder un centavo** (Lab 2).
- [ ] Leer un plan `EXPLAIN` y decir si usa índice, por qué, y cuál crear (Lab 3); explicar por qué `WHERE total + 0 = ?` no usa el índice.
- [ ] Dibujar dos transacciones concurrentes que provocan *write skew* y explicar cómo evitarlo.
- [ ] Implementar de memoria un **árbol B** (inserción con división preventiva) y razonar su altura (Lab 3).
- [ ] Diseñar una API REST con paginación por cursor, errores uniformes, idempotencia y ETag, y documentarla en OpenAPI (Lab 4).
- [ ] Guardar una contraseña correctamente, emitir/verificar un JWT estricto y explicar los 5 ataques típicos a JWT (Lab 5).
- [ ] Probar tu app contra *XSS*, *CSRF*, *SQL injection*, *open redirect* y *path traversal* y mostrar la defensa de cada una (Lab 5).
- [ ] Verificar la firma de un webhook, rechazar *replays* y procesar cada evento **una sola vez** aunque llegue duplicado (Lab 6).
- [ ] Demostrar con un test que un tenant no puede leer ni modificar datos de otro (Lab 6).
- [ ] Construir una interfaz accesible (navegable con teclado y lector de pantalla) en TypeScript ⚠️.
- [ ] Mantener > 80 % de cobertura en la lógica crítica del proyecto con una pipeline de CI en verde.
- [ ] Laboratorios `ejercicios/fase_04/` en verde (6/6).

## 5. Recursos de la fase
- 🎓 **MIT 6.031** (*Software Construction*; especificaciones, tests, tipos y diseño), **CMU 15-445** (*Database Systems*; árbol B, planes, transacciones y MVCC: base de los Labs 2 y 3), **Full Stack Open** (React, TypeScript, testing, GraphQL, CI; gratuito) y *Google Engineering Practices* (cómo revisar y enviar cambios).
- 📖 *A Philosophy of Software Design* (Ousterhout), *Refactoring* (Fowler), *Clean Code* (con ojo crítico) y *Software Engineering at Google*; *Designing Data-Intensive Applications* (capítulos 2–7: se retomará en la Fase 5); *Use The Index, Luke* (índices SQL, gratis en línea), documentación de **PostgreSQL**, *High Performance MySQL/PostgreSQL* como referencia.
- 🧩 **roadmap.sh** (Backend, Frontend, PostgreSQL, API Design, Cyber Security), **PostgreSQL Exercises** (pgexercises.com), **SQLBolt** / **Mode SQL Tutorial** (SQL interactivo), **OWASP Cheat Sheet Series** y **OWASP Top 10**, **PortSwigger Web Security Academy** (laboratorios de ataque, gratis), **The Twelve-Factor App**, MDN Web Docs, web.dev (rendimiento y accesibilidad).
- Material de la Academia: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md), [Checklist de code review](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md), [Plantilla de Design Doc](../../plantillas_big_tech/DESIGN_DOC_RFC.md), [Postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md).

## 6. Preparar el entorno (hacer en la semana 1)
Los laboratorios corren con **Python 3.10+** y nada más (SQLite viene incluido en Python). Para el proyecto necesitas además:

```powershell
# Verifica Python y SQLite (los labs solo necesitan esto)
python --version
python -c "import sqlite3; print('SQLite', sqlite3.sqlite_version)"
python -m unittest discover -s ejercicios/fase_04    # saldrá en rojo hasta que completes los retos
```
```powershell
# Para el proyecto (instalar una sola vez) ⚠️ no ejecutado al construir la academia
winget install OpenJS.NodeJS.LTS          # Node + npm (frontend)
winget install Docker.DockerDesktop       # PostgreSQL y Redis en contenedores
docker run --name pg -e POSTGRES_PASSWORD=dev -p 5432:5432 -d postgres:16
docker run --name redis -p 6379:6379 -d redis:7
```
- SQLite basta para aprender SQL, pero **el proyecto debe correr en PostgreSQL**: `EXPLAIN ANALYZE`, `FOR UPDATE`, tipos, índices parciales y *row-level security* son diferencias reales.
- Elige **un** backend para el SaaS: **FastAPI** (Python), Django, o Node/NestJS. Esta guía usa Python en los laboratorios y conceptos neutrales en el proyecto.
- Crea desde el día 1 un repositorio con `.gitignore` (incluye `.env`), CI mínima (`python -m unittest`) y *pre-commit* con un detector de secretos (Lab 5 te enseña por qué).

## 7. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Entorno; acoplamiento/cohesión; SOLID; módulos profundos | Lab 1 (Strategy, descuentos) |
| 2 | Patrones: Observer, Factory/Registro, Repository, DI, Adapter | Lab 1 (hasta Adapter) |
| 3 | Decorator, Result, refactoring; pirámide de tests, TDD, fakes | **Lab 1 completo** + una *kata* con TDD |
| 4 | SQL: JOIN, agregaciones, anti-joins, subconsultas | Lab 2 (consultas básicas) |
| 5 | CTE recursivas, funciones de ventana | Lab 2 (consultas avanzadas) |
| 6 | Normalización, restricciones, migraciones de datos y de esquema | **Lab 2 completo** |
| 7 | Páginas, árbol B, índices, `EXPLAIN` | Lab 3 (índices y ArbolB) |
| 8 | ACID, aislamiento, MVCC, bloqueo optimista, transferencias atómicas | **Lab 3 completo** |
| 9 | NoSQL, Redis, estrategias de caché, modelado orientado a consultas | Lectura + FakeRedis (inicio Lab 6A–B) |
| 10 | Diseño REST, errores, validación, paginación, OpenAPI | Lab 4 (rutas, errores, validación, paginación) |
| 11 | Idempotencia, ETag, límite de tasa, WSGI, GraphQL (visión) | **Lab 4 completo** |
| 12 | Contraseñas, sesiones, JWT, OAuth 2.0/OIDC, RBAC | Lab 5 (primera mitad) |
| 13 | OWASP: XSS, CSRF, inyección, redirecciones, traversal, secretos, TOTP | **Lab 5 completo** |
| 14 | TypeScript y React; **arranque del SaaS** (modelo de datos, migraciones, auth) | Esquema + login funcionando |
| 15 | Estado, *data fetching*, formularios, accesibilidad; API del SaaS | CRUD con roles y paginación |
| 16 | Pagos simulados, webhooks idempotentes, multi-tenancy | **Lab 6 completo** + webhook en el SaaS |
| 17 | Tests (> 80 % crítico), E2E, CI, `EXPLAIN ANALYZE` e índices reales | CI verde + informe de rendimiento |
| 18 | Despliegue con HTTPS, documentación OpenAPI, README, quiz ≥ 80 % | **SaaS publicado** |
| 19–20 | Colchón: nivel avanzado, auditoría, pruebas E2E, monitoreo | Mejoras y portafolio |

**Ritmo de práctica:** 1 sesión semanal de **revisión de código** (revisa un PR ajeno o tu propio PR de hace una semana con el [checklist](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md)) y 1 de **SQL deliberado** (3 ejercicios de pgexercises.com sin mirar la solución).

## 8. Proyecto de portafolio: Plataforma SaaS Full-Stack en producción

**Problema.** Construir un producto SaaS pequeño pero **real**, con usuarios que se registran, pertenecen a una organización (tenant), tienen roles y pagan un plan. Puedes elegir el dominio (gestor de tareas, CRM mínimo, reservas, facturación, seguimiento de hábitos...). Lo importante no es la idea, sino que **toda la ingeniería** esté presente.

**MVP (obligatorio)**
- **Autenticación** con contraseñas hasheadas (PBKDF2/bcrypt/Argon2), sesiones o JWT de vida corta con refresco, cierre de sesión y bloqueo por intentos fallidos (Lab 5).
- **Autorización RBAC** (p. ej. `owner`, `admin`, `miembro`, `lector`) aplicada **en el servidor** en cada endpoint; la UI solo oculta, nunca protege.
- **Modelo relacional normalizado** en PostgreSQL con claves foráneas, restricciones y **migraciones versionadas** que se aplican en CI y en el despliegue.
- **Consultas optimizadas:** al menos 3 consultas críticas con `EXPLAIN ANALYZE` *antes y después* de crear el índice adecuado, documentadas en el README (sin N+1).
- **API REST** documentada con **OpenAPI**: errores uniformes, validación, paginación por cursor, `429` con `Retry-After`, `Idempotency-Key` en los `POST` que cobran.
- **Pagos simulados con webhooks**: un "proveedor" falso (script o servicio) que envía eventos firmados; tu API verifica firma y marca de tiempo, procesa **idempotentemente** y concilia (Lab 6).
- **Frontend** en TypeScript con formularios validados, estados de carga/error/vacío, navegación por teclado y contraste adecuado ⚠️.
- **Pruebas:** unitarias para la lógica de dominio, integración contra una BD real (la misma de producción) y **cobertura > 80 % en la lógica crítica** (autenticación, permisos, pagos, multi-tenancy).
- **Entrega:** CI (tests + linter + detección de secretos), variables de entorno, **HTTPS** y `README` con instrucciones de arranque en un solo comando.

**Nivel avanzado**
- **Redis** para caché (*cache-aside* con caché negativa y *single-flight*) y *rate limiting* por usuario/IP (Lab 6).
- **Multi-tenant con aislamiento demostrable:** filtro obligatorio por `tenant_id` + *row-level security* de PostgreSQL ⚠️ + test "mutante" que intenta cruzar tenants.
- **Auditoría** de acciones sensibles (quién, qué, cuándo, desde dónde) en una tabla de solo-inserción.
- **Pruebas E2E con Playwright** de los 3 flujos principales (registro, uso principal, pago) ⚠️.
- **Monitoreo y alertas:** *health checks*, métricas de latencia/errores y una alerta real; un **postmortem** de un fallo provocado.
- 2FA con TOTP (el Lab 5 ya implementa el núcleo).

**Estructura sugerida**
```
saas/
├── backend/
│   ├── app/{main.py,config.py,auth/,tenants/,billing/,api/,domain/,repos/}
│   ├── migrations/{0001_inicial.sql,0002_indices.sql,...}
│   └── tests/{unit/,integration/,contract/}
├── frontend/
│   ├── src/{components/,pages/,api/,hooks/}
│   └── e2e/                      # Playwright
├── docs/{openapi.yaml,ARQUITECTURA.md,SEGURIDAD.md,RENDIMIENTO.md,ADR/}
├── .github/workflows/ci.yml
├── docker-compose.yml            # postgres + redis + app
└── README.md                     # arranque, decisiones, límites conocidos, capturas
```

**Criterios de aceptación**
1. Un usuario nuevo puede registrarse, crear su organización, invitar a otro usuario con rol limitado y pagar un plan simulado de principio a fin.
2. Un usuario del tenant A **no puede** leer, modificar ni borrar datos del tenant B (adivinando ids, manipulando el cuerpo o las cabeceras); hay tests que lo demuestran.
3. Reenviar 5 veces el mismo webhook produce **un solo** cambio de estado; un webhook con firma incorrecta o con marca de tiempo antigua es rechazado y registrado.
4. Cada consulta crítica documenta su plan (`EXPLAIN ANALYZE`), el índice que la acelera y la mejora medida en milisegundos con un volumen realista (≥ 100 000 filas).
5. `docs/SEGURIDAD.md` lista el OWASP Top 10 con la defensa concreta de tu proyecto (o "no aplica" justificado).
6. La CI está en verde, la cobertura crítica es > 80 % y la aplicación responde por **HTTPS** en una URL pública.
7. Alguien que no eres tú puede ejecutar `docker compose up` y ver la aplicación funcionando siguiendo solo tu README.

> **Atajo pedagógico:** el Lab 6 ya contiene el núcleo verificable de pagos, webhooks, caché y multi-tenancy en Python. Úsalo como **especificación ejecutable**: la lógica de tu SaaS debe pasar los mismos escenarios (duplicados, replays, ids ajenos), aunque la reimplementes en tu framework.

## 9. Evaluación de cierre de fase
1. 9 módulos marcados en `index.html`.
2. `python ejercicios/fase_04/verificar_fase_04.py` → **6/6 labs**.
3. Quiz Fase 4 con ≥ 80 %.
4. SaaS publicado en GitHub **y desplegado con HTTPS**, con README, OpenAPI, CI en verde y cobertura crítica > 80 %.
5. Informe `docs/RENDIMIENTO.md` con al menos 3 planes `EXPLAIN ANALYZE` antes/después.
6. `docs/SEGURIDAD.md` con el análisis OWASP Top 10 y la evidencia de las pruebas de ataque que ejecutaste.
7. Una **revisión de código real**: abre un PR en tu propio repo (o uno ajeno de código abierto) y reseña otro con el [checklist](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md).
8. Un **postmortem sin culpa** de un fallo que provocaste (p. ej. una migración que bloqueó la tabla o un webhook duplicado).
9. **Entrevista simulada** (45 min) de diseño de API + SQL + seguridad, grabada o con un compañero.

## 10. Errores típicos de la fase
- **Abstraer demasiado pronto:** tres líneas parecidas no justifican una jerarquía de clases; extrae el patrón cuando el tercer caso lo exija (Regla de tres).
- **Mockear todo:** un test lleno de `mock.assert_called_with` prueba la implementación, no el comportamiento; prefiere *fakes* en memoria y tests de integración con BD real.
- **Dinero con `float`:** usa enteros en la unidad mínima (centavos) o `Decimal`; nunca `0.1 + 0.2`.
- **`SELECT *` y N+1:** traes columnas que no usas o ejecutas una consulta por fila; mide con `EXPLAIN` y con el contador de consultas del test.
- **Índices a ciegas:** un índice que el plan no usa solo ralentiza las escrituras; usa el orden correcto de columnas (igualdad primero, rango al final) y evita funciones sobre la columna indexada.
- **Confiar en el cliente:** validar solo en el frontend, ocultar un botón como "autorización", o aceptar `tenant_id` del cuerpo de la petición.
- **Migraciones que no se pueden repetir o que dejan la BD a medias:** cada una atómica, versionada, probada con datos reales y con plan de retroceso.
- **Hashear contraseñas con SHA-256 plano**, guardar tokens en `localStorage` sin pensar en XSS, o usar `alg: none`/secretos cortos en JWT.
- **Devolver errores internos al cliente** (trazas, SQL) y registrar contraseñas o tokens en los logs.
- **Webhooks sin firma, sin marca de tiempo o sin idempotencia:** el proveedor *siempre* reintenta; tu código verá el mismo evento dos veces.
- **Cobertura como fin:** 90 % de cobertura con aserciones vacías es peor que 70 % bien pensado; mide también ramas y mutaciones en lo crítico.
- **Frontend inaccesible "porque funciona con el ratón":** sin foco visible, sin etiquetas, sin contraste; pruébalo solo con el teclado.
- **Desplegar sin HTTPS ni variables de entorno:** secretos en el repositorio y `DEBUG=True` en producción.
