# Malla Curricular Maestra · Academia de Ingeniería de Software

**Duración total estimada:** 18–24 meses a 15–20 h/semana.
**Hito de empleabilidad:** al terminar la **Fase 4** (≈ mes 12–15) tendrás perfil *Junior/Mid empleable* con un SaaS full-stack en producción.

## Mapa panorámico

```
FASE 1 ──► FASE 2 ──► FASE 3 ──► FASE 4 ═══► FASE 5 ──► FASE 6
Fundamentos  Algoritmos  Sistemas    Ingeniería   Distribuidos  Especialización
+ Git        + Mate      + Redes     + BD + Web   + Cloud       + IA + Entrevistas
2-3 m        3-4 m       3-4 m       4-5 m        3-4 m         3-4 m
                                        ▲
                                  NIVEL EMPLEABLE
```

## Tabla resumen

| Fase | Nombre | Duración | Referentes | Proyectos insignia | Carpeta |
|---|---|---|---|---|---|
| 1 | Fundamentos de CS y Herramientas | 2–3 meses | Harvard CS50x, Berkeley CS 61A, MIT Missing Semester | Gestor CLI con JSON/CSV + tests; Clon de `grep`/`wc` | [fases/fase_01](fases/fase_01/README_FASE.md) |
| 2 | Matemáticas Discretas, Estructuras de Datos y Algoritmos | 3–4 meses | MIT 6.042J, MIT 6.006, Stanford CS161, Princeton Algorithms, Oxford/Cambridge | Autocompletado con Tries; Planificador de rutas Dijkstra + A* | [fases/fase_02](fases/fase_02/README_FASE.md) |
| 3 | Arquitectura, Sistemas Operativos y Redes | 3–4 meses | Nand2Tetris, CMU 15-213, MIT 6.1810, Stanford CS144 | Shell con pipes; Servidor HTTP multihilo | [fases/fase_03](fases/fase_03/README_FASE.md) |
| 4 | Ingeniería Moderna, BD y Full-Stack **[EMPLEABLE]** | 4–5 meses | MIT 6.031, CMU 15-445, Full Stack Open, Google Eng Practices | SaaS multi-usuario en producción | [fases/fase_04](fases/fase_04/README_FASE.md) |
| 5 | Sistemas Distribuidos, Cloud, DevOps, System Design | 3–4 meses | MIT 6.824, Kleppmann, Google SRE, AWS/GCP | Plataforma asíncrona con colas, K8s/Docker, CI/CD, Grafana | [fases/fase_05](fases/fase_05/README_FASE.md) |
| 6 | Especialización en "T", IA Aplicada, Estándares Big Tech | 3–4 meses | Stanford CS229, Berkeley CS 161, Stanford CS143, Hiring Bars | Capstone con usuarios reales + 3–5 PRs Open Source | [fases/fase_06](fases/fase_06/README_FASE.md) |

> **Estado de construcción de la Academia:** Entregas 1 a 6 completas = guías, plantillas, recursos, `index.html` y las **seis fases** (Fase 1 a Fase 6) con sus laboratorios y verificadores. La Academia está completa; los datos de las 6 fases que usa el campus web viven en `js/data.js` y el índice de lecciones en `js/manifest.js` (generado con `python scripts/generar_manifest.py`).

## Fase 1 — Fundamentos de CS y Herramientas (2–3 meses)
- **Referentes:** Harvard CS50x, UC Berkeley CS 61A, MIT Missing Semester.
- **Temas:** lógica, binario, stack vs. heap, abstracción, recursión, funciones de orden superior, POO, Linux/Bash, Git/GitHub.
- **Lecturas:** *Automate the Boring Stuff with Python*, *Think Like a Programmer*; Exercism, OSSU, GitHub Skills.
- **Proyectos:** gestor CLI persistente con tests; clon de `grep`/`wc`.
- **Stack:** Python 3, nociones de C, VS Code, Bash, Git, GitHub, Markdown.
- **Salida esperada:** escribes programas de 200–500 líneas con tests, usas Git con ramas y PRs, y te mueves cómodo en la terminal.

## Fase 2 — Discretas, Estructuras de Datos y Algoritmos (3–4 meses)
- **Referentes:** MIT 6.042J, MIT 6.006, Stanford CS161, Princeton Algorithms I & II.
- **Temas:** lógica proposicional, inducción, combinatoria, grafos, Big O/Ω/Θ, estructuras lineales y arbóreas, hash, heaps, tries, ordenamiento, backtracking, greedy, DP, BFS/DFS, Dijkstra, Prim, Kruskal.
- **Lecturas:** *Grokking Algorithms*, *Algorithm Design Manual*, CLRS (referencia); NeetCode 150, LeetCode, VisuAlgo.
- **Proyectos:** autocompletado con Tries y métricas de latencia; planificador de rutas con Dijkstra y A*.
- **Stack:** Python/C++/Java/Go, pytest, profilers.

## Fase 3 — Arquitectura, SO y Redes (3–4 meses)
- **Referentes:** Nand2Tetris, CMU 15-213, MIT 6.1810, Stanford CS144.
- **Temas:** lógica digital, CPU, jerarquía de memoria, ensamblador, procesos, hilos, planificación, memoria virtual, sistemas de archivos, concurrencia, TCP/IP, DNS, HTTP, TLS, sockets.
- **Lecturas:** *CS:APP*, *OSTEP*, *Computer Networking: A Top-Down Approach*, TeachYourselfCS, CodeCrafters.
- **Proyectos:** shell con pipes/redirecciones; servidor HTTP multihilo.
- **Stack:** Linux/WSL2, C/Go/Rust, curl, Wireshark, tcpdump, htop, strace, valgrind, SSH.

## Fase 4 — Ingeniería Moderna, BD y Full-Stack (4–5 meses) ★ EMPLEABLE
- **Referentes:** MIT 6.031, CMU 15-445, Full Stack Open, Google Engineering Practices.
- **Temas:** Clean Code, SOLID, patrones, refactoring, SQL avanzado, B-Tree, ACID, aislamiento, NoSQL, REST/GraphQL, OAuth2/JWT, OWASP Top 10, frontend moderno y testing.
- **Lecturas:** *A Philosophy of Software Design*, *Refactoring*, *Software Engineering at Google*; roadmap.sh, PostgreSQL Exercises, OWASP Cheat Sheets.
- **Proyecto:** SaaS multi-usuario con roles, `EXPLAIN ANALYZE`, webhooks de pago simulados, > 80 % cobertura crítica, HTTPS.
- **Stack:** TypeScript, Node/FastAPI/Django/Spring Boot, React/Next.js, PostgreSQL, Redis, ORM, Playwright/Jest/Pytest, OpenAPI.

## Fase 5 — Distribuidos, Cloud, DevOps y System Design (3–4 meses)
- **Referentes:** MIT 6.824, Kleppmann (Cambridge), Google SRE, AWS/GCP Architecture.
- **Temas:** CAP/PACELC, consistencia, replicación, sharding, Raft/Paxos, idempotencia, balanceo, cachés, CDN, colas, EDA, microservicios, contenedores, K8s, IaC, CI/CD, observabilidad, SLI/SLO/SLA, circuit breakers, rate limiting, capacity planning.
- **Lecturas:** *DDIA*, *SRE*, *System Design Interview 1 & 2*, ByteByteGo, System Design Primer.
- **Proyecto:** plataforma asíncrona con API Gateway, RabbitMQ/Kafka, workers en Docker, PostgreSQL + Redis, GitHub Actions, Grafana.
- **Stack:** Docker, Kubernetes, GitHub Actions, Terraform, AWS/GCP, Nginx, Kafka/RabbitMQ, Prometheus, Grafana, OpenTelemetry.

## Fase 6 — Especialización, IA Aplicada y Entrevistas (3–4 meses)
- **Referentes:** Stanford CS229, Berkeley CS 161, Stanford CS143, Hiring Bars.
- **Temas:** ingeniería con LLMs (APIs, RAG, evals, agentes, costos/latencia) + una ruta profunda: **A** Backend de alto rendimiento · **B** ML Engineering · **C** Ciberseguridad/DevSecOps · **D** Frontend/Mobile/WASM; papers; entrevistas (live coding, system design, STAR).
- **Lecturas:** *Staff Engineer*, *The Pragmatic Programmer*, *Cracking the Coding Interview*; Papers We Love, Pramp, Interviewing.io.
- **Proyectos:** Capstone en producción con ADRs, load tests y observabilidad; 3–5 PRs aceptados en Open Source.
- **Stack:** según ruta + k6/Locust.

## Dependencias entre fases

| Para empezar… | Necesitas dominar |
|---|---|
| Fase 2 | Funciones, recursión, tests básicos, Git (Fase 1) |
| Fase 3 | Estructuras de datos, Big O, C/Python cómodo (Fases 1–2) |
| Fase 4 | Algoritmos, HTTP/TCP, concurrencia básica (Fases 2–3) |
| Fase 5 | Full-stack + SQL + testing (Fase 4) |
| Fase 6 | Todo lo anterior; en especial sistemas distribuidos |

## Cómo medir que una fase está terminada
1. 100 % de módulos marcados en `index.html`.
2. Todos los laboratorios de `ejercicios/fase_0X/` pasan sus tests.
3. Quiz de la fase con ≥ 80 % de aciertos.
4. Proyectos insignia publicados en GitHub con README, tests y CI.
5. Puedes explicar cada tema clave sin apuntes (Feynman).

## Mapa de archivos
El campus web es estático y modular: sin dependencias externas ni *build step*. `index.html` carga `styles.css` y los archivos de `js/` en orden, igual en Vercel que en un servidor local (`python -m http.server 8000`).

```
├── index.html                      Campus interactivo (estructura liviana; carga CSS y JS)
├── styles.css                      Estilos del campus (tema claro/oscuro, móvil y escritorio)
├── js/
│   ├── data.js                     Fases, módulos, proyectos, biblioteca, cheatsheet, quizzes y mapeo Malla ↔ lecciones
│   ├── manifest.js                 Índice de lecciones GENERADO por scripts/generar_manifest.py (no editar a mano)
│   ├── videos.js                   Videos recomendados por lección
│   ├── markdown.js                 Lector de Markdown y resaltado de sintaxis
│   ├── widgets.js                  Ejercicios interactivos de las lecciones (Fases 1–6)
│   ├── sync.js                     Sincronización opcional entre dispositivos (Supabase): inicio de sesión por correo y fusión del progreso
│   └── app.js                      Vistas, progreso, repaso espaciado, Pomodoro y búsqueda (Ctrl+K)
├── sw.js                           Service worker (red primero, caché como respaldo sin conexión)
├── manifest.webmanifest            Datos para instalar el campus como app (PWA)
├── icons/                          icon.svg, icon-maskable.svg, icon-180.png, icon-192.png, icon-512.png
├── scripts/
│   ├── generar_manifest.py         Regenera js/manifest.js; ejecútalo si cambias los títulos ## de una lección
│   └── supabase_setup.sql          Crea la tabla «progreso» con sus permisos (ejecutar una vez en Supabase)
├── 00_GUIA_Y_HABITOS_BIG_TECH.md   Cómo estudiar: rutina, 70/30, Feynman y entorno en Windows
├── MALLA_CURRICULAR_MAESTRA.md     Este documento
├── Academia_Ingenieria_Software.md Visión general y flujo de estudio
├── Reglas_del_Proyecto.md          Normas de calidad para mantener la Academia
├── Perfil_del_Estudiante.md        Guía para crear tu MI_PERFIL.md privado (ignorado por Git)
├── plantillas_big_tech/            Design Doc / RFC, checklist de code review y postmortem
├── recursos/                       Biblioteca de universidades, glosario y cheatsheet extendido
├── fases/fase_01 … fase_06/        README_FASE.md y modulo_01.md … modulo_04.md de cada fase
└── ejercicios/fase_01 … fase_06/   Laboratorios, tests, verificador y soluciones de referencia
```
