# Fase 5 — Sistemas Distribuidos, Cloud, DevOps y Diseño de Sistemas ★ DE MID A SENIOR

| | |
|---|---|
| **Duración** | 3–4 meses (≈ 16–18 semanas a 20–25 h/semana; el campus suma **365 h** en 9 módulos) |
| **Referentes** | MIT 6.824/6.5840 (*Distributed Systems*) · Martin Kleppmann (*DDIA* y su curso de Cambridge) · *Site Reliability Engineering* (Google) · AWS/GCP *Well-Architected* y *Architecture Center* |
| **Lenguajes** | **Python 3** (laboratorios y simulaciones verificables en cualquier máquina) · YAML/HCL (infraestructura) · SQL · shell |
| **Herramientas** | Docker/Compose, Kubernetes (kind/minikube), GitHub Actions, Terraform, RabbitMQ o Kafka, Redis, PostgreSQL, Nginx, Prometheus, Grafana, OpenTelemetry, AWS o GCP |
| **Proyecto** | **Plataforma distribuida de procesamiento asíncrono** (API Gateway con límites, cola/log, workers escalables en Docker, PostgreSQL + Redis, CI/CD, dashboard de Grafana, pruebas de caos) |
| **Laboratorios** | `ejercicios/fase_05/` (6 retos, **369 tests**: particionado y balanceo, relojes/CRDTs/quórums, **Raft**, resiliencia, mensajería y eventos, IaC/CI/SLOs/métricas/orquestación) |
| **Prerrequisito** | Fases 1–4: algoritmos y estructuras, concurrencia, redes, SQL y transacciones, APIs, seguridad, testing, Git |

> **Por qué esta fase te hace *Senior*.** Hasta aquí construías aplicaciones que funcionan **en una máquina**. Un ingeniero senior diseña sistemas que **siguen funcionando cuando partes de ellos fallan**, que crecen 100× sin reescribirse, que se despliegan varias veces al día sin miedo y que se pueden **operar y diagnosticar** a las 3 a. m. Esa combinación —correctitud bajo fallos parciales, escala, automatización y observabilidad— es lo que separa a quien implementa tareas de quien responde por un sistema.

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. **Razonar sobre fallos parciales:** distinguir *caído* de *lento*, usar **idempotencia** y reintentos seguros, y elegir un modelo de fallos para tu sistema.
2. **Ordenar eventos sin reloj global:** relojes de Lamport y vectores de versiones; detectar escrituras concurrentes y resolverlas (LWW, hermanos, **CRDTs**).
3. **Elegir y justificar una consistencia:** linealizable, causal, eventual; entender **CAP/PACELC** sin eslóganes y dimensionar **quórums** (R + W > N).
4. **Particionar y replicar datos:** hash consistente con nodos virtuales, rangos, *hot keys*, líder-seguidor, multi-líder y sin líder; prevenir *split brain* (fencing, leases).
5. **Explicar e implementar el núcleo de Raft:** elecciones, replicación del log, regla de commit del término actual y las **cuatro propiedades de seguridad**; saber probar un algoritmo distribuido con simulación determinista.
6. **Escalar y proteger servicios:** Ley de Little, latencia en la cola, balanceo (L4/L7, ponderado, *least connections*, potencia de dos), cachés y CDN, **límites de tasa**, contrapresión y *load shedding*.
7. **Construir sistemas resilientes:** *timeouts* y plazos, **reintentos con backoff + jitter + presupuesto**, *circuit breakers*, mamparos, degradación elegante y pruebas de caos.
8. **Diseñar sistemas asíncronos:** colas frente a logs, semánticas de entrega, **DLQ**, orden por partición, **outbox**, **sagas**, *event sourcing* y consumidores idempotentes («exactamente una vez» como efecto).
9. **Empaquetar y operar con contenedores y Kubernetes:** Dockerfile con caché y multi-stage, Compose, Pods/Deployments/Services/*probes*, *rolling updates*, HPA y diagnóstico sistemático.
10. **Automatizar la entrega:** **IaC** con Terraform (grafo, plan, estado, deriva), pipelines CI/CD como DAG con caché, estrategias *blue/green*/*canary* y migraciones de BD sin caída.
11. **Operar con números:** logs estructurados, métricas (RED/USE, cardinalidad), trazas (OpenTelemetry), **SLI/SLO/presupuesto de error**, alertas por tasa de quema, gestión de incidentes y **postmortems sin culpa**.
12. **Diseñar sistemas con método:** requisitos → estimación → API/datos → alto nivel → profundización → compromisos; resolver acortador de URLs, limitador, feed y chat, y defender las decisiones.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo | Laboratorios |
|---|---|---|---|---|
| 1 | Datos distribuidos y consenso: fallos, tiempo, consistencia, replicación, particionado, Raft | 1–5 | [modulo_01.md](modulo_01.md) | Labs 1, 2 y 3 |
| 2 | Escalado, resiliencia y mensajería: balanceo, cachés, límites, reintentos, breakers, colas, eventos | 6–9 | [modulo_02.md](modulo_02.md) | Labs 1 (balanceo), 4 y 5 |
| 3 | Contenedores, Kubernetes, IaC y CI/CD | 10–13 | [modulo_03.md](modulo_03.md) | Lab 6 |
| 4 | Observabilidad, SRE, System Design y **Proyecto** | 14–18 | [modulo_04.md](modulo_04.md) | Lab 6 + proyecto |

> **Correspondencia con `index.html`:** los 9 módulos del campus se agrupan así: *Datos distribuidos: CAP, consistencia, replicación y sharding* (40 h) + *Consenso: Raft y Paxos* (35 h) → módulo 1; *Escalado: balanceadores, cachés distribuidas y CDN* (25 h) + *Colas de mensajes y arquitecturas orientadas a eventos* (35 h) → módulo 2; *Contenedores y Kubernetes (bases)* (40 h) + *IaC y CI/CD* (30 h) → módulo 3; *Observabilidad y SRE* (30 h) + *System design: método, estimación y casos* (40 h) + *Proyecto: plataforma distribuida de procesamiento asíncrono* (90 h) → módulo 4. Los *circuit breakers y reintentos* que el campus lista en «Observabilidad y SRE» se estudian en el módulo 2 (donde se practican, Lab 4) y se retoman en el 4. Marca cada casilla del campus cuando completes su tema.

> **Alcance honesto de lo verificado.** Los **seis laboratorios son Python de biblioteca estándar y *simulan* los sistemas** (red, relojes, discos y procesos son objetos deterministas): eso permite pruebas reproducibles —incluida una simulación de Raft con caídas, particiones y pérdida de mensajes que verifica las invariantes en cada paso— y sus 369 tests se ejecutaron en verde contra una solución de referencia (repitiendo las pruebas con hilos y aleatorias). **No** sustituyen a operar el sistema real. Todo lo de **Docker, Docker Compose, Kubernetes, Terraform, GitHub Actions, Nginx, RabbitMQ/Kafka, Prometheus/Grafana/OpenTelemetry, PostgreSQL y servicios de nube** que aparece en los módulos es material de estudio que **no se ejecutó en el entorno donde se construyó esta academia** (solo había Python): está marcado con ⚠️. Ejecútalo tú y trata cualquier discrepancia con tu versión como un hallazgo valioso, no como un error de la guía. Los laboratorios de MIT 6.824 están en Go; aquí el mismo algoritmo se practica en Python para centrarte en la lógica.

## 3. Temas obligatorios
- **Fundamentos:** falacias de la computación distribuida, fallo parcial, modelos de fallo (parada, recuperación, omisión, partición, bizantino), modelos de tiempo (síncrono/asíncrono/parcialmente síncrono), idempotencia.
- **Tiempo y orden:** relojes físicos y su deriva, Lamport, vectores de versiones, orden causal, TrueTime (concepto), hermanos y resolución de conflictos.
- **Consistencia y replicación:** linealizable/secuencial/causal/eventual, lectura de tus escrituras, **CAP y PACELC**, líder-seguidor (síncrona/asíncrona/semisíncrona), multi-líder, sin líder (Dynamo), quórums, reparación en lectura, anti-entropía, *split brain*, *fencing tokens*, **CRDTs** (G/PN-Counter, LWW, OR-Set).
- **Particionado:** por rango, por hash, **hash consistente con nodos virtuales**, hash de encuentro, particiones fijas, claves calientes, rebalanceo, **filtros de Bloom**.
- **Consenso:** problema, FLP, Paxos (visión), **Raft** (términos, elección, replicación, commit, Figura 8, membresía, snapshots), usos (etcd, Consul, ZooKeeper), commit en dos fases y sagas.
- **Escala y rendimiento:** Ley de Little, utilización y colas, latencia de cola (*tail latency*), escalado vertical/horizontal, servicios sin estado, L4/L7, algoritmos de balanceo, health checks, *connection draining*, cachés (niveles, LRU/LFU/TTL, patrones, estampida/penetración/avalancha), CDN y cabeceras de caché, planificación de capacidad, pruebas de carga.
- **Resiliencia:** *timeouts* y *deadlines*, reintentos con backoff exponencial y jitter, presupuesto de reintentos, circuit breaker, bulkhead, *fallback*, *hedging*, detección de fallos, AIMD, limitación de tasa (token bucket, ventana fija/deslizante), contrapresión, *load shedding*, chaos engineering.
- **Mensajería y eventos:** colas vs. logs, RabbitMQ (exchanges, ack, prefetch) y Kafka (particiones, grupos, offsets, retención, ISR), semánticas de entrega, DLQ, orden, *lag*, outbox, saga (coreografía/orquestación), event sourcing, CQRS, microservicios vs. monolito modular, API Gateway, contratos.
- **Contenedores y orquestación:** namespaces/cgroups/capas, Dockerfile (caché, multi-stage, no root), Compose, registros, Kubernetes (plano de control, `etcd`, Pods, Deployments, Services, Ingress, ConfigMaps/Secrets, StatefulSets, Jobs, HPA, *probes*, requests/limits, RBAC, NetworkPolicy), *rolling update*, diagnóstico.
- **IaC, CI/CD y nube:** Terraform (proveedores, estado remoto con bloqueo, plan/apply, deriva, módulos, reemplazo), GitHub Actions (jobs, `needs`, matriz, caché, secretos, OIDC, entornos con aprobación), *trunk-based*, *feature flags*, recreate/rolling/blue-green/canary/sombra, migraciones expandir-contraer, DORA, IaaS/PaaS/FaaS, IAM de mínimo privilegio, regiones/AZ, RTO/RPO, FinOps, seguridad de la cadena de suministro.
- **Observabilidad y SRE:** logs estructurados, RED/USE/señales doradas, Prometheus/PromQL/Grafana/Alertmanager, trazas y OpenTelemetry, **SLI/SLO/SLA**, presupuesto de error, tasa de quema y alertas multiventana, runbooks, gestión de incidentes, **postmortem sin culpa**, *toil*.
- **System Design:** método de 6 pasos, estimación (QPS, almacenamiento, ancho de banda), números de referencia, APIs y modelos de datos por patrón de acceso, casos (acortador, limitador, feed, chat, notificaciones), trade-offs y cómo presentarlos.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Explico por qué un *timeout* es ambiguo y diseño operaciones idempotentes con `Idempotency-Key`.
- [ ] Decido, para un sistema concreto, si es CP o AP durante una partición y qué ocurre con lecturas y escrituras.
- [ ] Calculo R, W y N para un servicio y justifico latencia, disponibilidad y tolerancia a caídas.
- [ ] Implementé (Lab 3) un nodo Raft que supera una simulación con caídas, particiones y pérdida de mensajes, y sé explicar cada invariante de seguridad.
- [ ] Reparto datos con hash consistente y mido cuánto se mueve al agregar un nodo.
- [ ] Dimensiono un servicio con la Ley de Little y mantengo la utilización por debajo del 70 %.
- [ ] Configuro reintentos con backoff+jitter+presupuesto, un circuit breaker y un bulkhead, y puedo demostrar con un experimento que evitan la cascada.
- [ ] Diseño un flujo asíncrono con cola o log, DLQ, orden por clave, outbox y consumidor idempotente.
- [ ] Escribo un Dockerfile multi-stage con buen uso del caché, un Compose del proyecto y un Deployment con *probes* y recursos ⚠️.
- [ ] Describo la arquitectura de Kubernetes y diagnostico un Pod en `CrashLoopBackOff`/`Pending`/`OOMKilled` ⚠️.
- [ ] Mi infraestructura está declarada en Terraform, el `plan` se revisa en un PR y sé reconocer un reemplazo destructivo ⚠️.
- [ ] Mi pipeline de CI es un DAG con caché, tests, escaneos y despliega siempre la misma imagen inmutable ⚠️.
- [ ] Hago una migración de esquema sin caída (expandir → migrar → contraer).
- [ ] Mi servicio emite logs JSON con `trace_id`, métricas RED y trazas; tengo un dashboard y una alerta real ⚠️.
- [ ] Defino SLOs con presupuesto de error y alertas de tasa de quema; sé mitigar primero y escribir un postmortem sin culpa.
- [ ] Resuelvo por escrito un caso de System Design con estimaciones, diagrama y compromisos explícitos en 45 minutos.

## 5. Recursos de la fase
- 🎓 **MIT 6.824 / 6.5840** (*Distributed Systems*: lecturas, vídeos y laboratorios de Raft y sharding; gratis), curso de **Martin Kleppmann** (*Distributed Systems*, Cambridge; gratis en YouTube), **Google SRE** (libros *SRE* y *The SRE Workbook*, gratis en sre.google), *AWS Well-Architected* y *Google Cloud Architecture Framework*.
- 📖 *Designing Data-Intensive Applications* (Kleppmann; la lectura central de la fase), *System Design Interview* vols. 1 y 2 (Alex Xu), *Release It!* (Nygard), *Accelerate* (Forsgren et al.), *Kubernetes Up & Running*, *Terraform: Up & Running*, *Observability Engineering*; artículos: **Raft** (Ongaro y Ousterhout), **Dynamo** (DeCandia et al.), **Time, Clocks and the Ordering of Events** (Lamport), **CAP twelve years later** (Brewer), **Spanner**, **Kafka**.
- 🧩 **raft.github.io** (visualización interactiva), **Jepsen** (análisis de bases de datos bajo fallos) y los artículos de Kyle Kingsbury, **The Amazon Builders' Library** («Timeouts, retries and backoff with jitter»), **System Design Primer** (GitHub), **ByteByteGo**, **roadmap.sh** (DevOps, Kubernetes, System Design), **Killercoda** y **Play with Docker** (prácticas en el navegador), **HashiCorp Developer** (tutoriales de Terraform), **Kubernetes the Hard Way**, documentación oficial de Docker, Kubernetes, Prometheus, Grafana y OpenTelemetry.
- Material de la Academia: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md), [Plantilla de Design Doc](../../plantillas_big_tech/DESIGN_DOC_RFC.md), [Postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md), [Checklist de code review](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md).

## 6. Preparar el entorno (hacer en la semana 1)
Los laboratorios corren con **Python 3.10+** y nada más:

```powershell
python --version
python -m unittest discover -s ejercicios/fase_05      # saldrá en rojo hasta que completes los retos
python ejercicios/fase_05/verificar_fase_05.py         # resumen por laboratorio
```
Para el módulo 3 y el proyecto necesitas además (instalar una sola vez) ⚠️ *no ejecutado al construir la academia*:
```powershell
winget install Docker.DockerDesktop            # Docker + Compose (y WSL 2 si Windows lo pide)
winget install Kubernetes.kubectl
winget install Kubernetes.kind                 # un cluster de Kubernetes local dentro de Docker
winget install Hashicorp.Terraform             # o OpenTofu
winget install GitHub.cli                      # gh: PRs y Actions desde la terminal
docker run --name rabbit -p 5672:5672 -p 15672:15672 -d rabbitmq:3-management
kind create cluster --name academia
```
- Cuenta gratuita en **AWS** o **GCP** *solo si* vas a desplegar de verdad: **activa alertas de presupuesto el primer día** y destruye todo (`terraform destroy`) al terminar cada práctica.
- Elige **un** broker para el proyecto: **RabbitMQ** (más sencillo; colas de trabajo) o **Kafka/Redpanda** (log particionado; más piezas). El Lab 5 modela ambos estilos.
- Crea desde el día 1 el repositorio del proyecto con `.gitignore` (incluye `.env` y `*.tfstate`), CI mínima (`python -m unittest`) y *pre-commit* con detector de secretos.

## 7. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Entorno; falacias, fallo parcial, modelos de fallo; idempotencia; relojes de Lamport y vectores | Lab 2 (relojes y vectores) |
| 2 | Consistencia, CAP/PACELC; replicación; quórums y reparación en lectura | Lab 2 (LWW, quórums) |
| 3 | CRDTs; particionado, hash consistente, Bloom | **Lab 2 completo** + Lab 1 (anillo) |
| 4 | Paxos (visión); **Raft**: elección y replicación del log | **Lab 1 completo** + Lab 3 (elecciones) |
| 5 | Raft: seguridad, Figura 8, simulación con caos y mutantes | **Lab 3 completo** |
| 6 | Capacidad (Little), latencia de cola, balanceo, cachés y CDN | Lab 4 (backoff y presupuesto) |
| 7 | Límites de tasa, sobrecarga, timeouts/plazos, circuit breaker, bulkhead, AIMD | **Lab 4 completo** |
| 8 | Colas vs. logs, semánticas de entrega, DLQ, RabbitMQ/Kafka | Lab 5 (cola, log, grupos) |
| 9 | Idempotencia, outbox, saga, event sourcing, microservicios | **Lab 5 completo** |
| 10 | Contenedores: Dockerfile, caché de capas, Compose | Dockerfile + Compose del proyecto; Lab 6 (topología y plan) |
| 11 | Kubernetes: arquitectura, objetos, *probes*, requests/limits, *rolling update*, HPA | Lab 6 (rolling y autoescalado); app en `kind` ⚠️ |
| 12 | IaC con Terraform: grafo, estado, plan, deriva, reemplazo; seguridad de IaC | Lab 6 (pipeline y matriz) |
| 13 | CI/CD: pipelines, estrategias de despliegue, migraciones sin caída, nube y costos | `ci.yml` del proyecto en verde ⚠️ |
| 14 | Observabilidad: logs, métricas (RED/USE), trazas, Prometheus/Grafana | **Lab 6 completo**; `/metrics` y dashboard |
| 15 | SRE: SLO, presupuesto de error, tasa de quema, incidentes, postmortems, caos | `docs/SLO.md` + primera alerta |
| 16 | System Design: método, estimación, acortador, limitador, feed, chat | **2 casos** resueltos por escrito |
| 17 | **Proyecto**: integración, idempotencia end-to-end, pruebas de caos | MVP funcionando con `docker compose up` |
| 18 | Proyecto avanzado, Design Doc, postmortem propio, entrevista simulada, quiz ≥ 80 % | **Proyecto publicado** |

**Ritmo de práctica:** 1 sesión semanal de **lectura de un artículo** (Raft, Dynamo, Spanner, Kafka, un postmortem público de AWS/GitHub/Cloudflare) con resumen de media página; 1 de **System Design** (un caso nuevo con cronómetro de 45 min); y 1 de **caos** una vez que tengas algo desplegado (rompe una cosa a propósito y escribe qué pasó).

## 8. Proyecto de portafolio: Plataforma distribuida de procesamiento asíncrono
Detalle completo (problema, arquitectura de referencia, MVP, nivel avanzado, estructura de carpetas, SLOs, **6 experimentos de caos obligatorios**, criterios de aceptación y una **especificación ejecutable** en Python): [módulo 4, sección 4](modulo_04.md#4-proyecto-de-portafolio-plataforma-distribuida-de-procesamiento-asíncrono). Resumen:

- **MVP:** API Gateway con límites de tasa e `Idempotency-Key` → servicio de trabajos con PostgreSQL y **outbox** → cola/log (RabbitMQ o Kafka) → **workers** Docker escalables con reintentos con backoff+jitter, **DLQ** y **consumidor idempotente** → Redis → **CI/CD** con GitHub Actions → **Prometheus + Grafana** (RED, profundidad de cola, *lag*, DLQ).
- **Avanzado:** Kubernetes con HPA por *lag* (KEDA), trazas OpenTelemetry de API a worker, Terraform, exactly-once *efectivo* demostrado con caos, prioridades, *webhooks* firmados, saga y alertas por tasa de quema.
- **Aceptación (extracto):** matar workers al azar durante 10 000 trabajos produce **exactamente un efecto por trabajo**; al escalar workers el rendimiento sube de forma medible; hay un dashboard, una alerta real, un Design Doc y un **postmortem sin culpa** de un fallo provocado.

> **Atajo pedagógico:** la sección 4.1 del módulo 4 simula el contrato completo (admisión con límite, cola, workers que mueren, reintentos, DLQ, idempotencia). Úsala como **especificación ejecutable**: tu plataforma real debe cumplir las mismas invariantes, aunque la construyas con otro lenguaje o broker.

## 9. Evaluación de cierre de fase
1. 9 módulos marcados en `index.html`.
2. `python ejercicios/fase_05/verificar_fase_05.py` → **6/6 labs**.
3. Quiz Fase 5 con ≥ 80 %.
4. Proyecto en GitHub con `docker compose up` funcional, CI en verde, dashboard (captura) y `docs/CAOS.md` con los 6 experimentos.
5. **Design Doc** del proyecto y **dos casos de System Design** por escrito (con estimaciones y compromisos), revisados por otra persona.
6. `docs/SLO.md` con SLIs, SLOs, presupuesto de error y alertas de tasa de quema; un **runbook** por alerta.
7. Un **postmortem sin culpa** de un fallo que provocaste, con acciones cerradas.
8. **Entrevista simulada** de 45 min de System Design (grabada o con un compañero) y un mini-informe con tres compromisos que defiendes.
9. Una **lectura crítica** de un artículo fundacional (Raft o Dynamo) explicada en 10 minutos sin mirar las notas.

## 10. Errores típicos de la fase
- **Asumir que la red es fiable:** diseñar sin pensar qué pasa cuando un mensaje se pierde, se duplica o llega tarde. Pregunta siempre «¿y si esto falla *justo aquí*?».
- **Reintentar sin idempotencia, sin backoff o sin presupuesto:** convierte una degradación en una caída total.
- **Confiar en relojes de pared** para ordenar eventos o decidir quién ganó.
- **Elegir consistencia o disponibilidad por moda:** no existe «lo mejor»; existe lo adecuado a *este* dato (un saldo no es un «me gusta»).
- **Optimizar para el promedio:** el usuario sufre el p99, y con *fan-out* el p99 de cada dependencia se vuelve la norma.
- **Operar al 100 % de utilización o con colas infinitas:** la latencia explota; mejor rechazar rápido.
- **«Exactamente una vez» como promesa de transporte:** no existe; construye idempotencia.
- **Microservicios prematuros** (o un monolito distribuido con base de datos compartida): empieza con un monolito modular.
- **Infraestructura a clics y secretos en el repositorio o en el estado:** pierdes reproducibilidad y seguridad.
- **Monitorear causas en vez de síntomas:** alertar por CPU en vez de por el SLO genera ruido y deja pasar fallos reales.
- **Probar solo el camino feliz:** si no has matado un worker a propósito, no sabes si tu sistema es resiliente.
- **Postmortems que buscan culpables:** si el sistema permite que una persona lo rompa con un comando, el error es del sistema.
- **Sobre-diseñar:** un diseño de «escala de Google» para 100 usuarios es un error de ingeniería. Empieza simple, mide y evoluciona.

⬅️ [Fase 4](../fase_04/README_FASE.md) · ➡️ [Módulo 1](modulo_01.md) · [Fase 6](../fase_06/README_FASE.md) *(se genera en la Entrega 6)*
