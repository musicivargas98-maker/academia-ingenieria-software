# Fase 6 — Especialización en «T», IA Aplicada y Estándares Big Tech ★ DE SENIOR A REFERENTE

| | |
|---|---|
| **Duración** | 3–4 meses (≈ 16 semanas a 20–25 h/semana; el campus suma **575 h** en 8 módulos, de las que ≈ 345 h son de **una sola ruta** que tú eliges) |
| **Referentes** | Stanford **CS229** (*Machine Learning*) · UC Berkeley **CS 161** (*Computer Security*) · Stanford **CS143** (*Compilers*) · los *hiring bars* públicos de Google, Meta y Amazon · *Staff Engineer* (Will Larson) · OWASP · *AI Engineering* (Chip Huyen) |
| **Lenguajes** | **Python 3** (laboratorios y demostraciones verificables en cualquier máquina) · el lenguaje de tu ruta: **Rust/Go/C++** (A), **PyTorch** (B), **herramientas de seguridad** (C), **TypeScript/WebAssembly/móvil** (D) |
| **Herramientas** | APIs de LLMs, SQLite/pgvector, k6 o Locust, GitHub y `gh`, Docker, Burp Suite/ZAP/Vault (ruta C), PyTorch (ruta B), `perf`/flamegraphs (ruta A), Lighthouse/DevTools (ruta D) |
| **Proyecto** | **Capstone en producción con usuarios reales** + **3–5 PRs aceptados en Open Source** |
| **Laboratorios** | `ejercicios/fase_06/` (6 retos, **349 tests**: LLMs sin red, ML desde cero, seguridad, alto rendimiento, compilador/VM/DOM virtual, entrevistas y herramientas del capstone) |
| **Prerrequisito** | Fases 1–5, **en especial sistemas distribuidos** (Fase 5): el capstone se opera con SLOs, resiliencia y observabilidad |

> **Por qué esta fase te hace *referente*.** Con las Fases 1–5 eres un ingeniero capaz de construir y operar sistemas completos. Esta fase añade lo que separa a un buen senior de alguien a quien **buscan**: (1) **una profundidad reconocible** («T»: eres la persona a quien se acude para X), (2) **dominio de la ingeniería con IA** (hoy transversal a toda ruta), (3) **evidencia pública y verificable** (un producto con usuarios, PRs aceptados, medidas), y (4) **la capacidad de demostrarlo bajo presión** en una entrevista. Nada de esto se logra leyendo: se logra **entregando, midiendo y exponiéndose a la revisión de otras personas**.

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. **Construir aplicaciones con LLMs de forma fiable:** llamar a modelos con presupuesto y límites, exigir **salidas estructuradas validadas**, implementar **RAG** (troceado, BM25, embeddings, fusión RRF, contexto con presupuesto) y **evaluarlo por partes** (recuperación frente a generación).
2. **Evaluar y proteger sistemas con IA:** conjuntos dorados, puertas de calidad en CI, agentes con límites y detección de bucles, **inyección de prompts** (directa e indirecta), mínimo privilegio y control de costos con cachés.
3. **Elegir y profundizar una ruta** (A, B, C o D) con un proyecto que lo demuestre, y **explicar las otras tres** con criterio.
4. **(A) Razonar sobre rendimiento con evidencia:** percentiles y omisión coordinada, modelo de máquina, formato de cable (varints/protobuf), estructuras acotadas, perfiles.
5. **(B) Entrenar y evaluar modelos con honestidad:** descenso de gradiente, regularización, métricas adecuadas, **validación sin fuga**, comprobación numérica de gradientes, sesgo/equidad y **monitorización de deriva**.
6. **(C) Pensar como atacante para defender:** modelado de amenazas STRIDE, criptografía **compuesta y verificada contra vectores oficiales**, OWASP Top 10, secretos, cadena de suministro y registros a prueba de manipulación.
7. **(D) Construir interfaces rápidas y accesibles:** estado predecible, **reconciliación de DOM virtual** con claves, Core Web Vitals, WebAssembly como VM de pila con combustible, móvil *offline-first*.
8. **Leer papers técnicos con método:** tres pasadas, notas estructuradas, y explicar Dynamo, MapReduce, Raft, Spanner y *Attention Is All You Need* con sus compromisos.
9. **Superar entrevistas de coding:** el método de 8 pasos, **14 patrones** verificados contra fuerza bruta y comunicación en voz alta.
10. **Preparar System Design y conductual:** método de seis pasos, banco de historias **STAR** con cifras y **negociación** informada.
11. **Lanzar y operar un producto:** ADRs válidos, versionado semántico y *changelog* automáticos, **pruebas de carga** (humo/carga/estrés/pico/resistencia), SLOs, copias restauradas, caos y **postmortem sin culpa**.
12. **Contribuir a Open Source con profesionalidad:** elegir proyecto, PRs pequeños y bien redactados, revisión por pares, licencias y políticas de contribución asistida por IA.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo | Laboratorios |
|---|---|---|---|---|
| 1 | Ingeniería con IA y LLMs (transversal) | 1–4 | [modulo_01.md](modulo_01.md) | **Lab 1** |
| 2 | Rutas de especialización A, B, C y D (eliges **una** profunda) | 3–12 | [modulo_02.md](modulo_02.md) | Lab 4 (A) · Lab 2 (B) · Lab 3 (C) · Lab 5 (A/D) |
| 3 | Lectura de papers y preparación de entrevistas | 9–16 | [modulo_03.md](modulo_03.md) | **Lab 6 (parte A)** |
| 4 | Capstone en producción, Open Source y carrera | 8–16 | [modulo_04.md](modulo_04.md) | Lab 6 (parte B) + proyecto |

> **Correspondencia con `index.html`:** los 8 módulos del campus se agrupan así: *Ingeniería con IA y LLMs* (50 h) → módulo 1; *Ruta A · Backend y sistemas de alto rendimiento* (80 h) + *Ruta B · IA y Machine Learning Engineering* (80 h) + *Ruta C · Ciberseguridad y DevSecOps* (80 h) + *Ruta D · Frontend/Mobile avanzado y WebAssembly* (80 h) → módulo 2 (**eliges una**: marca la casilla de la que hagas en profundidad y deja las otras como «recorrido»; el campus no obliga a las cuatro); *Lectura de papers técnicos* (25 h) + *Preparación de entrevistas: coding, system design y STAR* (60 h) → módulo 3; *Capstone en producción y 3–5 PRs Open Source* (120 h) → módulo 4.
>
> **Sobre el 100 % de la fase:** el campus cuenta las 575 h de los 8 módulos; si eliges **una** ruta, harás ≈ 345 h de contenido troncal + tu ruta y marcarás las otras tres como «recorrido básico» (≈ 6–8 h). **Es una decisión consciente de la «T»**, no un incumplimiento. Si quieres el 100 % literal, las otras rutas pueden hacerse más adelante.

> **Alcance honesto de lo verificado.** Los **seis laboratorios son Python de biblioteca estándar** y trabajan **sin red y sin ninguna API**: el «modelo de lenguaje» del Lab 1 es una función que tú pasas (un doble de prueba), el «ML» del Lab 2 es álgebra y gradientes escritos a mano, la «seguridad» del Lab 3 compone `hmac`/`hashlib`/`sqlite3` y se valida contra **vectores oficiales de los RFC**, y el «alto rendimiento» del Lab 4 practica **las ideas** (formato de cable, estructuras acotadas, percentiles), no el lenguaje. Sus **349 tests** se ejecutaron en verde contra una solución de referencia, repitiéndolos varias veces; además cada patrón de entrevista del Lab 6 se compara con **fuerza bruta** sobre miles de entradas aleatorias. **No** verifican la calidad de ningún modelo real ni sustituyen a operar un sistema de verdad. Todo lo que aparece con ⚠️ —**SDKs de proveedores de IA, PyTorch, Rust/Go/C++, gRPC, `perf`/flamegraphs, Burp Suite, Vault, Semgrep/CodeQL/ZAP, k6, Locust, GitHub Actions, Docker, un navegador con DevTools, compiladores de WebAssembly, SDKs móviles y el flujo de PRs de GitHub**— es material de estudio que **no se ejecutó en el entorno donde se construyó esta academia** (solo había Python). Ejecútalo tú y trata cualquier discrepancia con tu versión como un hallazgo, no como un error de la guía. Las orientaciones sobre **licencias, privacidad, negociación y carrera** son generales y **no constituyen asesoría legal ni profesional**.

## 3. Temas obligatorios
- **IA aplicada:** tokens y ventana de contexto, muestreo, alucinación; APIs (mensajes, sistema, herramientas, *streaming*, *prompt caching*); **prompting como especificación**, salidas estructuradas con validación y reintento; **RAG** (troceado, BM25, embeddings, búsqueda híbrida y RRF, reordenadores, citas verificables); **evaluaciones** (conjunto dorado, precisión/recall@k, MRR, exactitud y F1, LLM como juez y sus sesgos, regresiones en CI); **agentes** (ReAct, diseño de herramientas, límites, trayectorias, MCP); costo, latencia y cachés (de prefijo, exacta, semántica), enrutado de modelos; **seguridad** (inyección directa e indirecta, tríada letal, defensa en profundidad, PII, mínimo privilegio, OWASP LLM Top 10).
- **Ruta A:** percentiles, omisión coordinada, Amdahl/Little, jerarquía de memoria, localidad, GC y asignaciones, sincronización y lock-free, E/S asíncrona, protobuf/gRPC (varints, zigzag, enmarcado, evolución de esquemas), perfiles y flamegraphs, Rust/Go/C++.
- **Ruta B:** problema de aprendizaje, regresión y clasificación, descenso de gradiente, regularización, k-NN, árboles y *boosting*, redes y retropropagación, partición y validación cruzada, métricas (exactitud, precisión, recall, F1, AUC), **fuga de datos**, desbalance, equidad, PyTorch, MLOps y deriva (PSI).
- **Ruta C:** STRIDE y modelado de amenazas, criptografía aplicada (hash, HMAC, KDF, TOTP, cifrado autenticado, firmas), tokens firmados, OWASP Top 10, inyección/XSS/recorrido de rutas/SSRF, cabeceras, gestión de secretos (Vault), SAST/SCA/DAST en CI, SBOM, firmas de artefactos, registros inmutables, respuesta a incidentes, práctica ética y legal.
- **Ruta D:** arquitectura de UI y estado, renderizado (CSR/SSR/SSG/*islands*), **DOM virtual y reconciliación con claves**, Core Web Vitals (LCP, INP, CLS) y presupuestos de rendimiento, TypeScript, accesibilidad (WCAG), i18n, **WebAssembly** (VM de pila, sandbox, memoria lineal), móvil (nativo/multiplataforma/PWA, *offline-first*, sincronización).
- **Lenguajes y compiladores (transversal A/D):** lexer, parser Pratt, optimización por plegado de constantes, bytecode y VM de pila, límites de ejecución.
- **Papers:** método de tres pasadas; Dynamo, MapReduce, Raft, Spanner (TrueTime), Transformers; lecturas recomendadas.
- **Entrevistas:** proceso y criterios de evaluación, método de 8 pasos, 14 patrones de coding, plan de 12 semanas, System Design, **STAR** con banco de historias, negociación, simulacros.
- **Capstone y carrera:** descubrimiento de usuarios, Design Doc, **ADRs**, SemVer + commits convencionales + *changelog*, pruebas de carga (k6/Locust), SLOs, copias restauradas, caos, *production readiness*, Open Source (flujo, PRs, licencias, IA y contribuciones), portafolio, trayectoria hacia *Staff*.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Mi aplicación con LLM tiene **conjunto dorado**, métricas separadas de recuperación y respuesta, y una **puerta de calidad en CI** que bloquea regresiones.
- [ ] Sé estimar el **costo y la latencia** de un flujo con LLM y aplico al menos tres palancas (recuperar menos, caché de prefijo/semántica, enrutado).
- [ ] Puedo explicar la **inyección indirecta**, la tríada letal y por qué el **mínimo privilegio** es la defensa principal.
- [ ] Elegí **una ruta** con razones escritas y tengo un **proyecto de ruta** publicado, con medidas, límites y «qué no resolví».
- [ ] Informo latencias con **percentiles** y sé corregir la omisión coordinada *(A)* · evalúo modelos **sin fuga** y con la métrica correcta *(B)* · he hecho un **modelo de amenazas STRIDE** y verifico criptografía con vectores oficiales *(C)* · he mejorado una métrica de **Core Web Vitals** con evidencia *(D)*.
- [ ] Explico en 5 minutos, con sus trade-offs, **Dynamo, MapReduce, Raft, Spanner y Attention**, y tengo notas de ≥ 6 papers.
- [ ] Resuelvo problemas de coding con el **método de 8 pasos**, hablando en voz alta, y **pruebo mi solución contra fuerza bruta**.
- [ ] Tengo un **banco de 6–8 historias STAR** con cifras y he hecho ≥ 6 simulacros con feedback escrito.
- [ ] Mi capstone está **en producción con usuarios reales**, con SLO escrito, alerta por tasa de quema, copia **restaurada**, informe de carga, ADRs válidos, caos y un postmortem.
- [ ] Tengo **3–5 PRs fusionados** en Open Source, publicados con contexto, y he revisado al menos un PR ajeno.

## 5. Recursos de la fase
- 🎓 **Stanford CS229** (*Machine Learning*; notas y vídeos gratis) · **UC Berkeley CS 161** (*Computer Security*; gratis en línea) · **Stanford CS143** (*Compilers*) · ***Crafting Interpreters*** (Nystrom; gratis en línea) · **PortSwigger Web Security Academy** (gratis) · **web.dev** (Core Web Vitals y rendimiento) · **MIT 6.824/6.5840** (Fase 5) para releer los papers de sistemas.
- 📖 ***AI Engineering*** y ***Designing Machine Learning Systems*** (Huyen) · ***Staff Engineer*** y ***The Staff Engineer's Path*** · ***The Pragmatic Programmer*** · ***Cracking the Coding Interview*** · ***Elements of Programming Interviews*** · ***Systems Performance*** (Gregg) · ***Hands-On Machine Learning*** (Géron) · ***Security Engineering*** (Anderson; gratis) · ***Threat Modeling*** (Shostack) · ***Release It!*** · ***Software Engineering at Google*** (gratis).
- 🧩 **Papers We Love** (lecturas y grupos) · **opensource.guide** y **firsttimersonly** (guías para contribuir) · **OWASP** (Top 10, ASVS, Top 10 para LLM) · documentación de tu proveedor de LLM (**fíjate en la versión del modelo y de la API**) · **Pramp** e **Interviewing.io** (simulacros).
- Material de la Academia: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md), [Plantilla de Design Doc](../../plantillas_big_tech/DESIGN_DOC_RFC.md), [Checklist de code review](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md), [Postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md), [Hábitos Big Tech](../../00_GUIA_Y_HABITOS_BIG_TECH.md).

## 6. Preparar el entorno (hacer en la semana 1)
Los laboratorios corren con **Python 3.10+** y nada más:

```powershell
python --version
python -m unittest discover -s ejercicios/fase_06      # saldrá en rojo hasta que completes los retos
python ejercicios/fase_06/verificar_fase_06.py         # resumen por laboratorio
```
Para el capstone, la ruta y los PRs necesitas además (instalar solo lo que uses) ⚠️ *no ejecutado al construir la academia*:
```powershell
winget install GitHub.cli                      # gh: forks, PRs e issues desde la terminal
winget install Git.Git                         # si aún no lo tienes
winget install Docker.DockerDesktop            # contenedores para el capstone
winget install k6                              # pruebas de carga (alternativa: pip install locust)
pip install anthropic                          # ejemplo de SDK de LLM (o el de tu proveedor)
```
- **Claves de API:** guárdalas **solo** en variables de entorno o un gestor de secretos; añade `.env` y `*.key` al `.gitignore` **antes** del primer *commit* y activa un detector de secretos (como el del Lab 3). **Activa límites de gasto** en el panel de tu proveedor desde el primer día.
- **Cuenta de GitHub** con 2FA, perfil público cuidado y (si vas a contribuir) tu correo configurado en Git (`git config user.email`).
- Para la **ruta**: A → un compilador de Rust o Go y `perf`/`py-spy`; B → `pip install torch` (o `torch` con CPU) y un *dataset* abierto; C → Burp Suite Community (o ZAP) **solo contra laboratorios autorizados**; D → Node.js, un navegador con DevTools y Lighthouse.
- Crea desde el día 1 el repositorio del capstone (`docs/adr/`, `docs/SLO.md`, `CONTRIBUTING.md`, licencia explícita, CI mínima con `python -m unittest` y escaneo de secretos).

## 7. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Entorno; tokens, API, prompting y salidas estructuradas | Lab 1 (texto, estructurado, costo) |
| 2 | **RAG**: troceado, BM25, embeddings, RRF, contexto con presupuesto | Lab 1 (recuperación) |
| 3 | **Evals**, agentes, cachés; recorrido corto de las rutas B y C | **Lab 1 completo** + conjunto dorado de 30 casos |
| 4 | Seguridad de LLMs; recorrido corto de las rutas A y D; **elegir ruta** | Documento «mi ruta y por qué» + proyecto de IA (asistente con RAG) |
| 5 | **Ruta** (semana 1 de 6): fundamentos y laboratorio principal | Lab de la ruta (primera mitad) |
| 6 | Ruta (2): laboratorio y lecturas; arranca el **descubrimiento del capstone** (5 entrevistas) | Lab de la ruta completo + resumen de entrevistas |
| 7 | Ruta (3): profundización; **Design Doc y ADRs** del capstone | Design Doc revisado + 5 ADRs válidos |
| 8 | Ruta (4); **MVP vertical delgado desplegado**; arranca el plan de patrones de coding | MVP en producción + 4 patrones del Lab 6 |
| 9 | Ruta (5): proyecto de ruta; papers (Dynamo, MapReduce); **primer PR de Open Source** (nivel 1) | Notas de 2 papers + PR nivel 1 |
| 10 | Ruta (6): cierre y publicación del proyecto de ruta; CI, calidad y pruebas del capstone | Proyecto de ruta publicado + CI en verde |
| 11 | **Operación del capstone**: observabilidad, SLO, alertas, copias | Panel + alerta por quema + copia restaurada |
| 12 | **Pruebas de carga** y corrección del cuello de botella; patrones 5–10; PR nivel 2 | Informe de carga + PR nivel 2 |
| 13 | Seguridad y fiabilidad del capstone (amenazas, caos); papers (Raft, Spanner); simulacros 1–2 | Experimentos de caos + 2 simulacros |
| 14 | Usuarios: ampliar a 10–50 y recoger feedback; **patrones 11–14** (backtracking, DP, diseño); PR nivel 3 | Métricas de uso + PR nivel 3 |
| 15 | System Design y **STAR**; papers (Attention); simulacros 3–6; PR nivel 4 | Banco STAR + ≥ 6 simulacros |
| 16 | **Cierre**: postmortem, release 1.0.0, demo grabada, retrospectiva, quiz ≥ 80 %, portafolio | **Capstone publicado** + 3–5 PRs fusionados |

**Ritmo de práctica:** cada semana, (1) **1 paper** (notas de media página), (2) **2–3 problemas** de coding con el método de 8 pasos, probados contra fuerza bruta, (3) **1 mejora real** en el capstone con una medida antes/después y (4) **una entrada** en tu Cuaderno Técnico: qué decidí con números, qué fue intuición. Los PRs de Open Source van **escalonados** (semanas 9, 12, 14 y 15); si uno tarda en ser revisado, avanza con otro.

## 8. Proyectos de portafolio
**8.1 Capstone en producción.** Detalle, criterios, plan de 8 semanas, entregables, rúbrica de 100 puntos y lista de «preparado para producción»: [módulo 4](modulo_04.md#6-proyecto-el-capstone-criterios-de-aceptación). Resumen: un producto con **≥ 10 usuarios reales durante ≥ 2 semanas**, Design Doc y **5–12 ADRs**, CI/CD, **informe de carga** con cuello de botella corregido, **SLO y alerta por tasa de quema**, **copia restaurada**, ≥ 3 experimentos de caos, **postmortem sin culpa**, release 1.0.0 con changelog y demo de 10 minutos.

**8.2 Proyecto de ruta** (alimenta el capstone): A → servicio clave-valor con protocolo binario y **informe de carga a tasa constante** · B → clasificador de punta a punta con **evaluación honesta, monitorización de deriva y *model card*** · C → securización de un servicio con **modelo STRIDE, pipeline que bloquea secretos y dependencias vulnerables, registro encadenado** · D → aplicación con **presupuesto de rendimiento, offline y accesibilidad verificada** (detalle en el [módulo 2](modulo_02.md)).

**8.3 Asistente con RAG, evals y presupuesto** (módulo 1, sección 8): ≥ 40 casos dorados, citas verificables, `PresupuestoTokens` y `docs/SEGURIDAD_IA.md`.

**8.4 Contribuciones Open Source:** 3–5 PRs fusionados, **escalonados** (documentación → pruebas → bug pequeño → mejora discutida → impacto o revisión), cada uno con enlace y una línea de contexto en tu README personal (módulo 4, parte II).

> **Atajo pedagógico:** las **herramientas de verificación** de los laboratorios son tuyas para el capstone: `validar_adr` como *linter* en CI, `siguiente_version` y `generar_changelog` para automatizar *releases*, `perfil_de_carga` para diseñar la prueba de k6/Locust, `PresupuestoTokens`/`CacheSemantico` para controlar el gasto de LLM, `detectar_secretos`/`auditar_cabeceras` para el pipeline de seguridad y `percentil`/`HistogramaLog` para informar latencias.

## 9. Evaluación de cierre de fase (y de la Academia)
1. 8 módulos del campus tratados en `index.html` (los de las rutas que no elegiste, marcados como «recorrido» según la nota de la sección 2).
2. `python ejercicios/fase_06/verificar_fase_06.py` → **6/6 labs**.
3. Quiz de la Fase 6 con ≥ 80 %.
4. **Capstone en producción** con rúbrica ≥ 75/100 y **sin requisitos bloqueantes** incumplidos.
5. **3–5 PRs fusionados** en proyectos reales (al menos uno de nivel 3 o superior) y **una revisión** de un PR ajeno.
6. **≥ 6 simulacros** de entrevista con feedback escrito y **banco STAR** completo.
7. **Graduación de la Academia:** las 6 fases completas y sus laboratorios en verde (`verificar_fase_0X.py`), más tres artefactos públicos: **capstone**, **proyecto de ruta** y **portafolio** (README personal, PRs, al menos un artículo). **Y un Cuaderno Técnico vivo**: la academia termina; tu aprendizaje no.

## 10. Errores típicos de la fase
| Error | Consecuencia | Qué hacer |
|---|---|---|
| Intentar las cuatro rutas «a medias» | Sin profundidad demostrable | Una ruta profunda y recorrido corto del resto |
| Desplegar un asistente de IA sin evaluaciones | Regresiones invisibles | Conjunto dorado y puerta de calidad en CI |
| Mezclar datos y órdenes en el prompt | Inyección indirecta | Delimitar, escapar y **reducir privilegios** |
| Capstone sin usuarios | No hay evidencia de impacto | 5 entrevistas antes de codificar y 10 usuarios reales |
| Medir solo el promedio | Se oculta la cola | Percentiles, histogramas y tasa de llegada constante |
| ADRs escritos al final | No sirven para decidir | Escribirlos antes de implementar, con alternativas |
| «Practicar entrevistas» solo en silencio | No entrenas pensar y hablar a la vez | Simulacros con personas y grabaciones |
| Memorizar soluciones sin patrones | No transfiere | Aprender patrón, señal y prueba contra fuerza bruta |
| PRs grandes o sin hablar con los mantenedores | Rechazo y frustración | Pequeños, con *issue* previo y siguiendo `CONTRIBUTING.md` |
| Enviar código que no entiendes | Carga ajena y daño a tu reputación | Entender, probar y respetar las políticas de IA del proyecto |
| Dejar secretos en el historial de Git | Compromiso de cuentas | Detector en pre-commit y **rotar** si se filtró |
| Terminar la academia sin plan | El aprendizaje se detiene | Plan de 12 meses en el Cuaderno Técnico |

🎓 **Siguiente paso tras la Fase 6:** publica tu capstone, escribe un artículo sobre **lo que mediste**, elige un proyecto Open Source en el que quedarte mucho tiempo, busca un mentor (y sé mentor de alguien que está en la Fase 1) y vuelve a los papers de las Fases 5 y 6 cada pocos meses: **se leen distinto cuando has operado sistemas de verdad**.

⬅️ [Fase 5 — Sistemas Distribuidos, Cloud, DevOps y Diseño de Sistemas](../fase_05/README_FASE.md) · ➡️ [Módulo 1 — Ingeniería con IA y LLMs](modulo_01.md)
