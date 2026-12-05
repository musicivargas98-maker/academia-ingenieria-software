# Glosario de Ciencias de la Computación e Ingeniería

Orden alfabético. Términos técnicos en inglés se mantienen como en la industria.

## A
- **ABI (Application Binary Interface):** contrato a nivel binario entre programas y SO/librerías (convención de llamadas, tamaños de tipos).
- **ACID:** propiedades de transacciones: **A**tomicity (todo o nada), **C**onsistency (respeta invariantes), **I**solation (concurrentes no se ven a medias), **D**urability (lo confirmado sobrevive a fallos).
- **Abstracción:** ocultar detalles para exponer una interfaz simple.
- **API:** contrato para que un software use a otro.
- **Amortizado (análisis):** costo promedio por operación en una secuencia; `append` de lista dinámica es O(1) amortizado.

## B
- **B-Tree:** árbol balanceado multicamino optimizado para disco; base de índices de BD. Búsqueda O(log n).
- **Backpressure:** mecanismo para que un consumidor lento frene al productor.
- **BFS / DFS:** recorridos de grafos en anchura (cola) y en profundidad (pila/recursión).
- **Big O:** cota superior asintótica del crecimiento. **Ω** cota inferior, **Θ** cota ajustada.
- **Binding / Closure:** función que "recuerda" variables de su entorno léxico.

## C
- **Cache:** almacenamiento rápido de datos frecuentes. Políticas: LRU, LFU, TTL.
- **CAP:** en una partición de red, un sistema distribuido debe elegir entre **C**onsistencia y **A**disponibilidad. **PACELC** extiende: en ausencia de partición (Else), elige entre Latencia y Consistencia.
- **CI/CD:** integración y entrega/despliegue continuos.
- **Concurrencia vs. paralelismo:** concurrencia = manejar varias tareas solapadas; paralelismo = ejecutarlas simultáneamente en varios núcleos.
- **Context switch:** guardar/restaurar el estado de un proceso/hilo para cambiar de uno a otro.
- **CORS:** política del navegador que limita peticiones entre orígenes.
- **CRDT:** estructura de datos replicada que converge sin coordinación.
- **CTE:** *Common Table Expression*, `WITH` en SQL.

## D
- **Deadlock:** hilos esperándose circularmente por recursos. Condiciones de Coffman: exclusión mutua, retener y esperar, no apropiación, espera circular.
- **Dependency Injection:** pasar dependencias desde fuera en vez de crearlas dentro.
- **DNS:** sistema que traduce nombres a IPs.
- **DP (Programación Dinámica):** resolver subproblemas solapados guardando resultados (memoización/tabulación).

## E
- **Eventual consistency:** si cesan las escrituras, todas las réplicas convergen.
- **Endianness:** orden de bytes (little/big endian).

## F
- **File descriptor:** entero que identifica un recurso abierto (archivo, socket, pipe).
- **Fork:** crear un proceso hijo copia del padre (Unix).

## G
- **Garbage collection:** liberación automática de memoria inalcanzable.
- **Greedy:** elegir la mejor opción local esperando óptimo global.

## H
- **Hash table:** mapa clave→valor con función hash; O(1) promedio.
- **Heap (estructura):** árbol binario completo con propiedad de orden; base de colas de prioridad.
- **Heap (memoria):** región de memoria dinámica gestionada manualmente o por GC.
- **HTTP/1.1, 2, 3:** versiones del protocolo web; HTTP/2 multiplexa, HTTP/3 usa QUIC sobre UDP.

## I
- **Idempotencia:** repetir una operación produce el mismo efecto que hacerla una vez.
- **Índice (BD):** estructura auxiliar que acelera consultas a costa de escrituras y espacio.
- **Inducción matemática:** demostrar caso base + paso inductivo.
- **Invariante:** condición que siempre se cumple en cierto punto del programa.

## J
- **JWT:** token firmado con claims; no cifra por defecto.
- **JIT:** compilación en tiempo de ejecución.

## L
- **Latency vs. throughput:** tiempo por petición vs. peticiones por segundo.
- **Load balancer:** reparte tráfico entre instancias (round-robin, least connections, hashing).
- **Linearizability:** consistencia fuerte; cada operación parece instantánea en un orden global.

## M
- **Memoria virtual:** abstracción que da a cada proceso su espacio de direcciones, mapeado por paginación.
- **Mutex:** exclusión mutua para proteger secciones críticas.
- **MVCC:** control de concurrencia multiversión (PostgreSQL).
- **Monolito modular:** una sola unidad desplegable con límites internos claros.

## N
- **N+1 query:** 1 consulta + N consultas adicionales por cada resultado; antipatrón de ORM.
- **Normalización:** diseñar tablas para reducir redundancia (1FN, 2FN, 3FN, BCNF).
- **NP-completo:** problemas verificables en tiempo polinómico a los que se reduce todo NP.

## O
- **OAuth 2.0:** protocolo de delegación de autorización.
- **OOP:** programación orientada a objetos: encapsulación, herencia, polimorfismo, abstracción.
- **Observabilidad:** inferir el estado interno a partir de logs, métricas y trazas.

## P
- **Paginación (memoria):** dividir memoria en páginas de tamaño fijo (4 KiB).
- **Paxos / Raft:** algoritmos de consenso. Raft: líder, términos, replicación de log.
- **Pipe:** canal unidireccional entre procesos (`|`).
- **Polimorfismo:** distintos tipos responden a la misma interfaz.
- **Postmortem:** análisis posterior a un incidente.

## Q
- **Quorum:** mayoría requerida para decidir (W + R > N garantiza lectura de la última escritura).

## R
- **Race condition:** resultado depende del orden de ejecución no controlado.
- **RAG:** *Retrieval-Augmented Generation*: recuperar documentos relevantes y pasarlos como contexto a un LLM.
- **Rate limiting:** limitar peticiones por ventana de tiempo (token bucket, leaky bucket).
- **Recursión:** función que se llama a sí misma con un caso base.
- **Refactoring:** cambiar estructura interna sin alterar comportamiento externo.
- **REST:** estilo arquitectónico sobre HTTP con recursos y verbos.

## S
- **Sharding:** particionar datos horizontalmente entre nodos.
- **SLI / SLO / SLA:** indicador / objetivo / acuerdo contractual de nivel de servicio.
- **SOLID:** SRP, OCP, LSP, ISP, DIP.
- **Socket:** punto final de comunicación de red.
- **Stack (memoria):** región LIFO para llamadas a funciones y locales.
- **Semáforo:** contador para controlar acceso concurrente.

## T
- **TCP / UDP:** transporte confiable orientado a conexión vs. datagramas sin garantías.
- **TDD:** escribir test fallido → implementar → refactorizar.
- **TLS:** cifrado y autenticación del transporte (HTTPS).
- **Thread vs. proceso:** hilos comparten espacio de memoria; procesos no.
- **Trie:** árbol de prefijos para cadenas.

## U-Z
- **Unicode / UTF-8:** estándar de caracteres y su codificación variable en bytes.
- **Vector clock:** estructura para ordenar causalmente eventos distribuidos.
- **Virtualización / Contenedor:** VM virtualiza hardware; contenedor aísla procesos compartiendo kernel.
- **WebSocket:** canal bidireccional persistente sobre HTTP.
- **XSS / CSRF / SQLi:** vulnerabilidades web de inyección de scripts, falsificación de petición y inyección SQL.
- **YAGNI:** "You Aren't Gonna Need It": no construyas lo que no necesitas aún.
- **Zero-copy:** transferir datos sin copias intermedias en memoria de usuario.
