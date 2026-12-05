# Módulo 2 — Rutas de especialización (A, B, C y D) — el eje vertical de la «T»

| | |
|---|---|
| **Duración** | Semanas 3–12. **Eliges UNA ruta como profunda** (≈ 80 h, 6–8 semanas) y haces un recorrido corto (≈ 6–8 h) de las otras tres |
| **Temas del campus (`index.html`)** | *Ruta A · Backend y sistemas de alto rendimiento* · *Ruta B · IA y Machine Learning Engineering* · *Ruta C · Ciberseguridad y DevSecOps* · *Ruta D · Frontend/Mobile avanzado y WebAssembly* (4 × 80 h) |
| **Laboratorios** | [Lab 2 — Machine Learning desde cero](../../ejercicios/fase_06/lab02_ml.py) (Ruta B, 35 tests) · [Lab 3 — Seguridad](../../ejercicios/fase_06/lab03_seguridad.py) (Ruta C, 54 tests) · [Lab 4 — Alto rendimiento](../../ejercicios/fase_06/lab04_rendimiento.py) (Ruta A, 56 tests) · [Lab 5 — Compilador, VM y DOM virtual](../../ejercicios/fase_06/lab05_compilador.py) (Rutas A y D, 65 tests) |
| **Lecturas por ruta** | A: *Systems Performance* (Gregg), *The Rust Programming Language* o *The Go Programming Language*, *Designing Data-Intensive Applications* · B: Stanford **CS229**, *Hands-On Machine Learning* (Géron), *Deep Learning* (Goodfellow et al.), *Designing Machine Learning Systems* (Huyen) · C: Berkeley **CS 161**, OWASP Top 10 y ASVS, *The Web Application Hacker's Handbook*, *Threat Modeling* (Shostack), *Security Engineering* (Anderson; gratis) · D: *web.dev*, *High Performance Browser Networking* (Grigorik), documentación de WebAssembly, Stanford **CS143** / *Crafting Interpreters* (Nystrom; gratis) |
| **Prerrequisito** | Fases 1–5. Módulo 1 recomendado (la IA es transversal a las cuatro rutas) |

> **Qué es una «T» y por qué.** Un ingeniero en forma de **T** tiene **amplitud** (sabe lo suficiente de todo para colaborar: lo que hiciste en las Fases 1–5) y **una profundidad** donde es el referente del equipo. La amplitud sin profundidad produce a alguien intercambiable; la profundidad sin amplitud, a alguien que no se puede integrar. Esta fase **te hace elegir** la profundidad. No es una decisión irreversible, pero **sí exige renunciar durante unas semanas a las otras tres**: 80 horas bien dirigidas a una sola ruta valen más que 20 h en cada una.

> **Alcance honesto de lo verificado.** Los **cuatro laboratorios y todos los bloques `python` de este módulo son Python de biblioteca estándar** y se ejecutaron en verde. Lo que exige otras herramientas —**Rust, Go, C++, gRPC, `perf`/flamegraphs, PyTorch, Burp Suite, Vault, Semgrep/CodeQL/ZAP, un navegador con DevTools, un compilador de WebAssembly, SDKs móviles**— está marcado ⚠️ y **no se ejecutó** al construir esta academia (solo había Python). Python **no** es el lenguaje de rendimiento de la Ruta A ni el de las bibliotecas de ML en producción: aquí sirve para **entender y verificar los algoritmos** (formatos de cable, descenso de gradiente, criptografía compuesta, reconciliación de DOM) antes de usar las herramientas reales.

## Mapa de laboratorios

| Ruta | Laboratorio | Qué practicarás | Lo que NO cubre (⚠️ tendrás que hacerlo fuera) |
|---|---|---|---|
| A | **Lab 4** | Varints/protobuf, buffer circular, LRU+TTL, percentiles, omisión coordinada, histograma logarítmico, MapReduce, medición | Rust/Go/C++, gRPC real, `perf`, flamegraphs, `io_uring` |
| B | **Lab 2** | Álgebra, regresión lineal y logística por gradiente, k-NN, métricas, validación cruzada, red neuronal con retropropagación verificada con gradiente numérico | PyTorch, GPU, datasets reales, MLOps |
| C | **Lab 3** | Tokens firmados, HOTP/TOTP con vectores RFC, PBKDF2, escáner de secretos, rutas seguras, SQL parametrizado, cabeceras, STRIDE, registro encadenado | Burp Suite, Vault, SAST/DAST, criptografía asimétrica |
| D | **Lab 5** | Lexer, parser Pratt, optimizador, bytecode y VM de pila, DOM virtual con diff/patch y reconciliación con claves | Navegador, DOM real, Wasm real, móvil |
| Todas | **Lab 1** (módulo 1) | LLMs, RAG, evals, agentes | — |

---

## 0. Cómo elegir tu ruta

Responde con honestidad a cuatro preguntas y puntúa cada ruta de 0 a 3:

| Pregunta | A · Backend/rendimiento | B · ML Engineering | C · Seguridad | D · Frontend/Móvil/Wasm |
|---|---|---|---|---|
| ¿Qué problema te quita el sueño (positivamente)? | «¿por qué esto tarda 40 ms y debería tardar 4?» | «¿cómo hago que esto aprenda de los datos y se mantenga bien?» | «¿cómo podría romperse esto y cómo lo evito?» | «¿cómo hago que esto se sienta instantáneo y claro?» |
| ¿Qué cursos de las Fases 1–5 disfrutaste más? | Sistemas (3), distribuidos (5) | Algoritmos (2), estadística | Redes, SO, seguridad web (3–4) | Web (4), UI |
| ¿Qué demanda de empleo ves cerca? | Infraestructura, bases de datos, trading, juegos | Datos, producto con IA | Banca, salud, nube, gobierno | Producto web/móvil, SaaS |
| ¿Qué te cuesta aburrirte de leer? | Perfiles y manuales de CPU | Matemáticas y papers | Informes de vulnerabilidades | Rendimiento web y accesibilidad |

**Reglas de decisión.** (1) Si dudas entre dos, elige la que **te dé evidencia pública** más fácil de producir (un repositorio con medidas, un modelo con evaluación honesta, un CTF resuelto, una app con métricas web). (2) **Ninguna ruta te exime del módulo 1**: la IA aplicada la usarás en todas. (3) Cada ruta termina con un **proyecto de ruta** (sección final de cada bloque) que alimenta tu capstone (módulo 4).

**Plan de las ~10 semanas:** semanas 3–4 el recorrido corto de las otras tres rutas (≈ 2 h por ruta + su lab de repaso); semanas 5–10 la ruta profunda con su lab, lecturas y proyecto; semanas 11–12 colchón y *demo*.

---

# RUTA A — Backend y sistemas de alto rendimiento

> **Idea central:** *no optimices lo que no mediste.* Casi todo el trabajo de rendimiento es **medir bien, encontrar el cuello de botella real y cambiar una cosa a la vez**.

## A.1 Medir antes de tocar
- **Latencia ≠ promedio.** La media oculta la cola: 99 peticiones de 10 ms y una de 5 s dan media de 60 ms y un p99 que ya es el pico. Informa **percentiles** (p50, p90, p99, p99.9) y el máximo. `percentil` del Lab 4 usa interpolación lineal (como `numpy.percentile`).
- **Throughput y latencia no se optimizan a la vez**: aumentar la concurrencia sube el rendimiento hasta la saturación y luego solo sube la latencia (Ley de Little, Fase 5).
- **Omisión coordinada.** Un generador de carga «cerrado» que espera la respuesta antes de enviar la siguiente petición **deja de enviar mientras el servidor está colgado**, y por tanto *no mide* las peticiones que habrían sufrido ese bloqueo: subestima la cola. `omision_coordinada(tiempos, intervalo)` añade las latencias «fantasma» que habrían tenido las peticiones omitidas. Los generadores buenos (wrk2, k6 con *constant-arrival-rate* ⚠️) envían a **tasa fija** independiente de las respuestas.
- **Medir un fragmento de código**: calienta (caches, JIT), repite, usa un reloj monótono de alta resolución y reporta **mediana y mínimo** (`medir`), no la media. Beware del código eliminado por el optimizador y de medir en una máquina ruidosa.
- **Histogramas de latencia**: guardar todas las muestras no escala. `HistogramaLog` agrupa en cubetas de **ancho relativo** fijo (error ≤ 1 %), con memoria `O(log(rango))`: es la idea de HdrHistogram y de los histogramas de Prometheus/OpenTelemetry.

```python
import math, random

def percentil(datos, p):
    s = sorted(datos); pos = (len(s) - 1) * p / 100
    lo = math.floor(pos); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)

def omision_coordinada(tiempos, intervalo):
    out = []
    for t in tiempos:
        out.append(t)
        falta = t - intervalo
        while falta > 0:
            out.append(falta); falta -= intervalo
    return out

# 1000 peticiones de 10 ms (una cada 10 ms) y UN bloqueo de 1 segundo en medio.
tiempos = [10.0] * 999 + [1000.0]
crudo = percentil(tiempos, 99.9)
real = percentil(omision_coordinada(tiempos, 10.0), 99.9)
assert crudo < 1000 and real > 400                      # el cliente "cerrado" casi ocultaba el desastre
assert percentil(tiempos, 50) == 10.0                    # la mediana no se entera de nada
assert sum(tiempos) / len(tiempos) < 11                  # y la media tampoco: 1 s entre 1000 = +1 ms

# Amdahl: aunque el 95 % sea paralelizable, 1000 nucleos no dan ni 20x.
amdahl = lambda p, n: 1 / ((1 - p) + p / n)
assert abs(amdahl(0.95, 10**9) - 20) < 1e-6 and amdahl(0.95, 8) < 6
```

## A.2 Dónde se va el tiempo (modelo de máquina)
Conocer unas **órdenes de magnitud** evita optimizar a ciegas (valores aproximados, varían por hardware):

| Operación | Orden de magnitud |
|---|---|
| Instrucción simple de CPU | ~0,3 ns |
| Acierto en caché L1 / L2 / L3 | ~1 ns / ~4 ns / ~20 ns |
| Acceso a memoria principal (fallo de caché) | ~100 ns |
| Lectura secuencial de 1 MB en RAM | ~50 µs |
| Lectura aleatoria en SSD NVMe | ~100 µs |
| Viaje de ida y vuelta en el mismo centro de datos | ~0,5 ms |
| Lectura aleatoria en disco rotatorio | ~5–10 ms |
| Ida y vuelta entre continentes | ~100–150 ms |

Consecuencias que debes saber justificar:
- **La localidad de datos manda.** Recorrer un arreglo contiguo es muchas veces más rápido que seguir punteros por una lista enlazada, aunque «ambos sean O(n)». Estructuras de **arreglos de estructuras vs. estructura de arreglos** (AoS/SoA), tipos compactos y evitar asignaciones en el camino caliente son la base del rendimiento en C++/Rust/Go.
- **Las asignaciones y el recolector de basura** (Go, Java, Python) crean pausas y presión; la solución es **reutilizar** (pools, buffers circulares), no asignar en bucles calientes.
- **Sincronización.** Un *lock* contendido serializa; alternativas: reducir la sección crítica, **fragmentar** el estado (*sharding* interno por hilo), estructuras sin bloqueo basadas en **comparar-e-intercambiar (CAS)** y **colas de un productor/un consumidor (SPSC)** como el buffer circular. Lock-free es difícil de acertar: se verifica con herramientas (ThreadSanitizer ⚠️, `loom` en Rust ⚠️) y con *stress tests*.
- **E/S asíncrona.** Un hilo por conexión no escala a decenas de miles; el modelo moderno es un **bucle de eventos** (`epoll`/`kqueue`/IOCP, `io_uring` en Linux ⚠️) o *green threads* (goroutines, async de Rust, `asyncio`). Regla: **las tareas intensivas en CPU no van en el bucle de eventos**; se delegan a hilos/procesos.
- **El cuello de botella casi nunca es el lenguaje**: suele ser la base de datos (N+1 consultas, falta de índices — Fase 4), la red (serialización, número de viajes), o un algoritmo `O(n²)` escondido.

## A.3 Formato de cable y gRPC: varints y protobuf
**Protocol Buffers** codifica mensajes en binario compacto. Es el formato de **gRPC** ⚠️ (HTTP/2 + protobuf + *streaming* bidireccional + generación de clientes). Entender el formato desmitifica «por qué es compacto y rápido»:

- Un **varint** usa 7 bits por byte; el bit alto dice «sigue». `300` → `AC 02`. Los números pequeños ocupan 1 byte.
- Un **enteros con signo** codificado como varint ocuparía 10 bytes si es negativo; **zigzag** (`0,-1,1,-2…` → `0,1,2,3…`) lo evita.
- Cada **campo** empieza con una clave `(número << 3) | tipo`; tipo 0 = varint, tipo 2 = longitud + bytes (cadenas, bytes, mensajes anidados). Los campos desconocidos se ignoran: esa es la base de la **compatibilidad hacia adelante y atrás** (nunca reutilices un número de campo; no cambies un tipo).
- **Enmarcado**: en TCP no hay límites de mensaje; se antepone la longitud. `desenmarcar` devuelve los mensajes completos y el **resto parcial** para la próxima lectura (el clásico error: asumir que un `recv` devuelve un mensaje entero).

```python
def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: out.append(b | 0x80)
        else: out.append(b); return bytes(out)

def leer_varint(d, pos=0):
    r = s = 0
    for i in range(pos, len(d)):
        r |= (d[i] & 0x7F) << s
        if not d[i] & 0x80: return r, i + 1
        s += 7
    raise ValueError("truncado")

zig = lambda n: ((n << 1) ^ (n >> 63)) & (2**64 - 1)
unzig = lambda z: (z >> 1) ^ -(z & 1)

def campo(num, v):
    if isinstance(v, int): return varint(num << 3) + varint(v)
    v = v.encode() if isinstance(v, str) else v
    return varint((num << 3) | 2) + varint(len(v)) + v

# Ejemplos OFICIALES de la documentacion de protobuf:
assert campo(1, 150) == bytes.fromhex("089601")                       # Test1 { int32 a = 1 } con a = 150
assert campo(2, "testing") == bytes.fromhex("120774657374696e67")     # Test2 { string b = 2 }
assert varint(300) == b"\xac\x02" and leer_varint(b"\xac\x02") == (300, 2)
assert [zig(n) for n in (0, -1, 1, -2, 2)] == [0, 1, 2, 3, 4]
assert len(varint(zig(-1))) == 1 and len(varint(2**64 - 1)) == 10

def enmarcar(m): return varint(len(m)) + m
def desenmarcar(buf):
    msgs, pos = [], 0
    while pos < len(buf):
        try: n, p = leer_varint(buf, pos)
        except ValueError: break
        if p + n > len(buf): break
        msgs.append(buf[p:p + n]); pos = p + n
    return msgs, buf[pos:]
flujo = enmarcar(b"uno") + enmarcar(b"dos")
for corte in range(len(flujo) + 1):                                    # el flujo llega troceado de cualquier manera
    a, resto = desenmarcar(flujo[:corte]); b, fin = desenmarcar(resto + flujo[corte:])
    assert a + b == [b"uno", b"dos"] and fin == b""
```

⚠️ Con gRPC real: defines un `.proto`, generas código (`protoc`/`buf`), y obtienes *stubs* tipados. Decisiones que debes poder defender: **unario vs. streaming**, *deadlines* propagados (como los `Plazo` de la Fase 5), códigos de estado, **balanceo del lado del cliente** (HTTP/2 multiplexa en una conexión: un balanceador L4 clásico reparte mal), y evolución del esquema sin romper clientes.

## A.4 Estructuras y patrones de bajo nivel
- **Buffer circular** (`BufferCircular`): capacidad fija, sin asignaciones tras crearse; `empujar` devuelve `False` si está lleno (**contrapresión**) y `empujar_sobrescribiendo` descarta lo antiguo (telemetría). Es la base de colas SPSC lock-free y de buffers de red.
- **Caché LRU con TTL** (`CacheLRUConTTL`): expulsa primero lo **caducado** y después lo menos usado; el reloj se inyecta para probarla sin esperar.
- **MapReduce** (`map_reduce`): *map* → *shuffle* por hash estable de la clave → *reduce*. Idea del paper de Google (módulo 3): el resultado **no depende del número de particiones**, y por eso se puede paralelizar y reintentar tareas.
- **Top-k con heap acotado** (`top_k_frecuentes`): `O(n log k)` frente a ordenar todo `O(n log n)`.

## A.5 Los lenguajes ⚠️ (no ejecutados aquí)
- **Rust**: *ownership* y *borrowing* garantizan **seguridad de memoria y de hilos en compilación** sin recolector. Curva de aprendizaje pronunciada, rendimiento de C++. Conceptos clave: `Result`/`Option`, *traits*, *lifetimes*, `Send`/`Sync`, `async` con un *runtime* (Tokio).
- **Go**: simplicidad, goroutines y canales, GC con pausas pequeñas, excelente para servicios de red. Conceptos: `context`, `select`, *race detector* (`go test -race`), `pprof`.
- **C++**: control total; el coste es la responsabilidad (*undefined behavior*). Usa C++ moderno (RAII, `unique_ptr`, `std::span`) y *sanitizers* (ASan/UBSan/TSan).
- **Herramientas de perfil**: `perf`, `py-spy`, `pprof`, **flamegraphs** (el ancho de cada caja es tiempo en CPU: busca las más anchas en la parte superior), `strace`, `bpftrace`. Primero **perfilar**, luego decidir.

## A.6 Proyecto de la Ruta A: «un servicio de claves-valor de alto rendimiento»
Servidor TCP con **protocolo binario propio estilo protobuf** (enmarcado + varints), almacén en memoria con LRU/TTL, **límite de conexiones y contrapresión**, métricas de latencia con histograma logarítmico y **informe de carga a tasa constante** (con corrección de omisión coordinada). Compara tu servidor con Redis (`redis-benchmark` ⚠️) y explica **con un perfil** dónde estás por detrás. Entregables: README con metodología, gráficos de p50/p99 vs. carga, y un *flamegraph* ⚠️ comentado.

**Cierre de la Ruta A.** [ ] Lab 4 en verde · [ ] sé informar latencias con percentiles y por qué la media miente · [ ] puedo explicar varints, zigzag y por qué protobuf evoluciona sin romper · [ ] he perfilado un programa real y cambiado **una** cosa con evidencia · [ ] sé cuándo **no** hace falta optimizar.

---

# RUTA B — IA y Machine Learning Engineering

> **Idea central:** *el modelo es la parte fácil.* La mayor parte del trabajo es **datos, evaluación honesta y operación**: no filtrar información del futuro, medir lo correcto y vigilar que el modelo siga funcionando cuando el mundo cambia.

## B.1 El problema de aprendizaje
Dado un conjunto de ejemplos `(x, y)`, buscamos una función `f` que **generalice** a ejemplos nuevos. Se trata de minimizar una **pérdida** `L(f(x), y)` promedio sobre los datos de entrenamiento **sin sobreajustar** (memorizar el ruido). Vocabulario esencial: **supervisado** (con etiquetas: regresión/clasificación) vs. **no supervisado** (agrupación, reducción de dimensión) vs. por refuerzo; **sesgo-varianza** (modelo muy simple subajusta; muy complejo sobreajusta); **hiperparámetros** (se eligen con validación, no se aprenden por gradiente).

## B.2 Regresión lineal y descenso de gradiente
Modelo `ŷ = w·x + b`. Pérdida **MSE** `= mean((ŷ − y)²)`. El **gradiente** apunta a donde la pérdida crece más rápido; avanzamos en sentido contrario con una **tasa de aprendizaje** `lr`:
```
dw_j = (2/n) Σ (ŷᵢ − yᵢ) · xᵢⱼ     db = (2/n) Σ (ŷᵢ − yᵢ)         w ← w − lr·dw
```
- `lr` demasiado alta **diverge** (la pérdida sube); demasiado baja, converge lentamente.
- **Estandariza** las variables (media 0, desviación 1): con escalas muy distintas el descenso zigzaguea. **Guarda** la media y desviación de **entrenamiento** y aplícalas a los datos nuevos (`aplicar_estandar`): recalcularlas con los datos de prueba es **fuga de datos** (*data leakage*).
- **Regularización L2** (`l2·Σw²`) encoge los pesos y reduce el sobreajuste; el sesgo `b` no se penaliza.
- **Solución cerrada**: para una variable `a = Cov(x,y)/Var(x)`, `b = ȳ − a·x̄` (`regresion_simple`).

```python
import math, random

def entrenar(X, y, lr=0.1, epocas=800):
    n, d = len(X), len(X[0]); w, b = [0.0] * d, 0.0
    for _ in range(epocas):
        err = [sum(wi * xi for wi, xi in zip(w, f)) + b - t for f, t in zip(X, y)]
        gw = [2 / n * sum(e * f[j] for e, f in zip(err, X)) for j in range(d)]
        w = [wi - lr * g for wi, g in zip(w, gw)]; b -= lr * 2 / n * sum(err)
    return w, b

rnd = random.Random(1)
X = [[rnd.uniform(-2, 2), rnd.uniform(-2, 2)] for _ in range(60)]
y = [3 * a - 2 * c + 1 for a, c in X]                       # la verdad: w = (3, -2), b = 1
w, b = entrenar(X, y)
assert abs(w[0] - 3) < 1e-3 and abs(w[1] + 2) < 1e-3 and abs(b - 1) < 1e-3

# COMPROBACION DE GRADIENTES: la herramienta que te salva de errores sutiles de retropropagacion.
def perdida(p):
    return sum((p[0] * f[0] + p[1] * f[1] + p[2] - t) ** 2 for f, t in zip(X, y)) / len(X)
def numerico(f, x, h=1e-6):
    g = []
    for i in range(len(x)):
        a, c = list(x), list(x); a[i] += h; c[i] -= h; g.append((f(a) - f(c)) / (2 * h))
    return g
p = [0.5, -0.5, 0.2]
err = [p[0] * f[0] + p[1] * f[1] + p[2] - t for f, t in zip(X, y)]
analitico = [2 / 60 * sum(e * f[0] for e, f in zip(err, X)), 2 / 60 * sum(e * f[1] for e, f in zip(err, X)), 2 / 60 * sum(err)]
assert all(abs(a - n) < 1e-5 for a, n in zip(analitico, numerico(perdida, p)))
```

## B.3 Clasificación
- **Regresión logística**: `p = σ(w·x + b)` con `σ(z) = 1/(1+e^{-z})` (`sigmoide` estable para |z| grande). Pérdida **entropía cruzada** `−mean(y ln p + (1−y) ln(1−p))`; el gradiente es sorprendentemente simple: `(p − y)·x`. Da **probabilidades**; el umbral (0,5 por defecto) es una **decisión de negocio**, no una constante.
- **k-NN**: sin entrenamiento; clasifica por votación de los `k` vecinos más cercanos. Sensible a la escala (estandariza) y caro en predicción.
- **Árboles y conjuntos** (Random Forest, *gradient boosting* como XGBoost/LightGBM ⚠️): suelen ser **lo mejor para datos tabulares** y se prueban antes que una red neuronal.
- **Redes neuronales**: composición de capas lineales y no lineales (`tanh`, ReLU). Una capa oculta resuelve **XOR**, que un modelo lineal no puede (test del Lab 2). **Retropropagación** = regla de la cadena aplicada de la salida hacia atrás; la prueba definitiva de que la tienes bien es que **un paso con `lr = 1` mueva cada peso exactamente su gradiente numérico** (test `test_retropropagacion_igual_a_gradiente_numerico`).

## B.4 Evaluar de verdad
**Separa los datos antes de mirar nada**: entrenamiento / validación (elegir hiperparámetros) / **prueba** (se usa **una vez**). `division_entrenamiento_prueba` y `pliegues_k` (validación cruzada) lo hacen reproducible con una semilla.

Métricas de clasificación binaria (`matriz_confusion` → `(tn, fp, fn, tp)`):
- **Exactitud** = aciertos/total. **Engaña con clases desbalanceadas**: un fraude del 1 % se «detecta» con 99 % de exactitud prediciendo siempre «no fraude».
- **Precisión** = `tp/(tp+fp)` (de lo que marqué, cuánto era cierto) y **recall** = `tp/(tp+fn)` (de lo cierto, cuánto encontré). Se compensan: elige según el **costo del error** (un cribado médico prioriza recall; un filtro que bloquea cuentas, precisión). **F1** = su media armónica.
- **AUC-ROC** = probabilidad de que un positivo puntúe por encima de un negativo; **no depende del umbral** ni de transformaciones monótonas de la puntuación.
- Para regresión: MSE, MAE y `R²` (0 = no mejor que predecir la media; puede ser negativo).

```python
def confusion(y, p):
    tn = sum(1 for a, b in zip(y, p) if a == 0 and b == 0); fp = sum(1 for a, b in zip(y, p) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y, p) if a == 1 and b == 0); tp = sum(1 for a, b in zip(y, p) if a == 1 and b == 1)
    return tn, fp, fn, tp

def auc(y, s):
    pos = [v for a, v in zip(y, s) if a == 1]; neg = [v for a, v in zip(y, s) if a == 0]
    return sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg) / (len(pos) * len(neg))

y = [0] * 95 + [1] * 5
siempre_no = [0] * 100
tn, fp, fn, tp = confusion(y, siempre_no)
assert (tn + tp) / 100 == 0.95 and tp == 0                       # 95 % de exactitud y CERO fraudes detectados
assert auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == 0.75          # ejemplo clasico de manual
assert auc([0, 1], [0.5, 0.5]) == 0.5                             # sin informacion: 0,5, no 0

# Fuga de datos: estandarizar con TODOS los datos "ve" el futuro.
train, test = [1.0, 2.0, 3.0], [100.0]
media = sum(train) / 3
assert (test[0] - media) > 50                                     # con la media de ENTRENAMIENTO el valor anomalo se nota...
media_fuga = sum(train + test) / 4
assert (test[0] - media_fuga) < (test[0] - media)                 # ...con la fuga, parece menos extremo
```

## B.5 Datos, sesgo y equidad
- **Calidad de datos > tamaño del modelo.** Revisa valores faltantes, duplicados, etiquetas ruidosas, unidades y **fugas** (variables que contienen la respuesta o solo existen *después* del evento).
- **Desbalance**: reponderar clases, remuestrear, ajustar el umbral, métricas adecuadas (recall, PR-AUC).
- **Sesgo y equidad**: un modelo puede ser «preciso» en conjunto y fallar en un subgrupo. Mide por grupo la **tasa de selección** (paridad demográfica) y la **tasa de verdaderos positivos** (igualdad de oportunidades). Qué definición de equidad usar es una **decisión de producto y ética**, con trade-offs matemáticos inevitables (no se pueden cumplir todas a la vez); lo que no es opcional es **medirlo y documentarlo** (*model card*).
- **Privacidad**: minimiza datos personales, anonimiza con cuidado (la «anonimización» ingenua se revierte) y valora técnicas como privacidad diferencial.

## B.6 PyTorch ⚠️ (no ejecutado aquí) y del cuaderno a producción
El bucle de entrenamiento que ya hiciste a mano tiene este aspecto en **PyTorch**; lo importante es que reconozcas cada pieza:

```py
import torch, torch.nn as nn
modelo = nn.Sequential(nn.Linear(2, 4), nn.Tanh(), nn.Linear(4, 1), nn.Sigmoid())
opt = torch.optim.SGD(modelo.parameters(), lr=0.5)
perdida = nn.BCELoss()
for epoca in range(2000):
    opt.zero_grad()                       # los gradientes se ACUMULAN: hay que ponerlos a cero
    p = modelo(X)                         # X: tensor (n, 2); y: tensor (n, 1) de floats
    l = perdida(p, y)
    l.backward()                          # retropropagacion automatica (autograd)
    opt.step()                            # w <- w - lr * grad
```
Qué te aporta el framework: **autograd** (no derivas a mano), operaciones en **GPU**, capas y optimizadores listos (Adam, *dropout*, normalización) y un ecosistema (`torch.utils.data`, `torchvision`, `transformers`). Qué **no** te quita: separar bien los datos, vigilar el sobreajuste (curvas de entrenamiento vs. validación), fijar semillas y comparar siempre con una **línea base simple** (el promedio, una regresión logística, un árbol).

**MLOps** (operar modelos): versiona **datos, código y modelo** (DVC/MLflow ⚠️); **pipeline reproducible**; **servir** (API síncrona, lote o *streaming*; el modelo es un artefacto que se despliega como cualquier servicio, con *canary* y *rollback* de la Fase 5); **monitoriza** latencia, calidad con etiquetas retrasadas y **deriva** (*drift*):
- **Deriva de datos**: la distribución de entrada cambia. Una medida común es el **PSI** (*Population Stability Index*) `Σ (aᵢ − eᵢ)·ln(aᵢ/eᵢ)` sobre cubetas; reglas orientativas: < 0,1 estable, 0,1–0,25 vigilar, > 0,25 cambio importante.
- **Deriva de concepto**: cambia la relación entrada→salida (el mundo cambió) aunque la entrada se vea igual.
- **Bucle de reentrenamiento** con puertas de calidad (el nuevo modelo debe **superar al actual** en el conjunto retenido y por segmentos antes de promoverse).

```python
import math

def psi(esperado, actual, eps=1e-6):
    tot_e, tot_a = sum(esperado), sum(actual)
    s = 0.0
    for e, a in zip(esperado, actual):
        pe, pa = max(e / tot_e, eps), max(a / tot_a, eps)
        s += (pa - pe) * math.log(pa / pe)
    return s

entrenamiento = [100, 300, 400, 150, 50]                    # histograma de una variable en entrenamiento
estable       = [105, 290, 410, 145, 50]
derivado      = [20, 100, 250, 350, 280]                    # la poblacion cambio de forma notable
assert psi(entrenamiento, estable) < 0.01
assert psi(entrenamiento, derivado) > 0.25                  # "cambio importante": alerta y revisar
assert abs(psi(entrenamiento, entrenamiento)) < 1e-12

# Equidad: mismas metricas, por grupo.
def tasas(y, p):
    sel = sum(p) / len(p)
    pos = [(a, b) for a, b in zip(y, p) if a == 1]
    tpr = sum(b for _, b in pos) / len(pos)
    return sel, tpr
yA, pA = [1, 1, 1, 0, 0, 0, 0, 0], [1, 1, 1, 0, 0, 0, 0, 0]       # el modelo acierta siempre en A
yB, pB = [1, 1, 1, 0, 0, 0, 0, 0], [1, 0, 0, 0, 0, 0, 0, 0]       # y se pierde 2 de 3 positivos en B
selA, tprA = tasas(yA, pA); selB, tprB = tasas(yB, pB)
assert (tprA, round(tprB, 3)) == (1.0, 0.333)                      # brecha de igualdad de oportunidades = 0,667
assert selA > selB                                                  # y de paridad demografica
```

## B.7 Proyecto de la Ruta B: «un clasificador de punta a punta con evaluación honesta»
Elige un problema con datos reales públicos (p. ej. cancelación de clientes, calidad del vino, diagnóstico de un conjunto médico abierto, clasificación de tickets). Entrega: (1) **línea base** simple y comparación con un modelo mejor; (2) **partición correcta** y validación cruzada, **sin fuga**; (3) métricas **por segmento** y análisis de errores con 20 ejemplos mal clasificados; (4) **API** de servicio con versionado de modelo, pruebas y monitorización de deriva (PSI) sobre las entradas; (5) **model card** con usos previstos, límites y sesgos medidos; (6) una nota de **qué haría falta para operarlo** (reentrenamiento, etiquetas, costos).

**Cierre de la Ruta B.** [ ] Lab 2 en verde (incluida la comprobación de gradientes de la red) · [ ] sé por qué la exactitud engaña y qué métrica elegir · [ ] sé separar datos sin fuga · [ ] puedo explicar sesgo-varianza y regularización · [ ] mi proyecto compara contra una línea base y documenta sus límites.

---

# RUTA C — Ciberseguridad y DevSecOps

> **Idea central:** *la seguridad es una propiedad del diseño, no un añadido.* Se razona desde un **modelo de amenazas** («¿quién querría atacar esto, con qué capacidades, y qué perdería yo?»), se aplican controles de **defensa en profundidad** y se **automatiza** la verificación en el pipeline.

> ⚖️ **Ética y legalidad.** Probar la seguridad de un sistema **sin autorización** es un delito en casi todas las jurisdicciones, aunque «solo mires». Practica **únicamente** en tus propias aplicaciones, en laboratorios hechos para ello (**PortSwigger Web Security Academy**, **OWASP Juice Shop**, **DVWA**, *Hack The Box*, *TryHackMe*, CTFs) o con **autorización escrita** (programas de *bug bounty* y sus reglas). La técnica ofensiva se estudia **para defender**.

## C.1 Modelado de amenazas (STRIDE)
Dibuja un **diagrama de flujo de datos** (entidades externas, procesos, almacenes, flujos, y **fronteras de confianza**). Para cada elemento, pregúntate por las seis categorías:

| Letra | Amenaza | Propiedad violada | Control típico |
|---|---|---|---|
| **S** | Suplantación (*Spoofing*) | Autenticidad | Autenticación fuerte, MFA, firmas |
| **T** | Manipulación (*Tampering*) | Integridad | HMAC/firmas, TLS, permisos, registros encadenados |
| **R** | Repudio | No repudio | Registros de auditoría a prueba de manipulación |
| **I** | Divulgación de información | Confidencialidad | Cifrado, control de acceso, minimización |
| **D** | Denegación de servicio | Disponibilidad | Límites de tasa, cuotas, redundancia |
| **E** | Elevación de privilegios | Autorización | Mínimo privilegio, validación, aislamiento |

`amenazas_stride(tipo)` y `modelo_amenazas` del Lab 3 enumeran qué categorías **aplican** a cada tipo de elemento (una entidad externa: S y R; un proceso: las seis; un almacén: T, R, I, D; un flujo: T, I, D). Después **prioriza** con probabilidad × impacto (`nivel_riesgo`: bajo/medio/alto/crítico) y decide: **mitigar**, **transferir** (seguro, proveedor), **aceptar** (documentado y firmado) o **eliminar** (quitar la funcionalidad). Un modelo de amenazas **vive**: se revisa en cada cambio de arquitectura.

## C.2 Criptografía aplicada (sin inventar nada)
**Regla de oro:** *no diseñes ni implementes tus propias primitivas criptográficas.* Usa bibliotecas revisadas (`cryptography`, libsodium) y **compón** lo que ya existe.
- **Hash** (SHA-256): integridad y huellas; **no** sirve para contraseñas (es rápido a propósito).
- **HMAC**: autenticidad e integridad con una clave compartida. **Compara siempre en tiempo constante** (`hmac.compare_digest`): una comparación con `==` filtra, por el tiempo que tarda, cuántos bytes iniciales coinciden.
- **Contraseñas**: hash **lento y con sal** (PBKDF2, **scrypt**, **bcrypt**, **Argon2** ⚠️ el recomendado hoy). `hash_password` usa PBKDF2-HMAC-SHA256 con un formato autodescriptivo (`pbkdf2$sha256$iter$sal$hash`) para poder **subir las iteraciones** más adelante (`necesita_rehash` y reescribir el hash tras un inicio de sesión correcto). Política de contraseñas moderna (NIST 800-63B): **longitud** y lista de contraseñas comunes, sin reglas de composición ni caducidad forzada (`problemas_password`).
- **MFA / TOTP**: contraseñas de un solo uso basadas en tiempo (RFC 6238 sobre HOTP, RFC 4226). El lab los valida contra los **vectores de prueba oficiales de los RFC**: la forma correcta de verificar cualquier criptografía es **contra vectores publicados**.
- **Cifrado**: **simétrico autenticado** (AES-GCM, ChaCha20-Poly1305) para datos; **asimétrico** (RSA, curvas elípticas: Ed25519, X25519) para firmas e intercambio de claves; **TLS** en tránsito. Gestión de claves (rotación, almacenamiento en HSM/KMS) es el problema difícil, no el algoritmo.
- **Números aleatorios**: `secrets`/`os.urandom` para todo lo de seguridad; **nunca** `random` (predecible).

```python
import hmac, hashlib, struct

def hotp(secreto, contador, digitos=6):
    mac = hmac.new(secreto, struct.pack(">Q", contador), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    num = struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF
    return str(num % 10 ** digitos).zfill(digitos)

S = b"12345678901234567890"                                   # secreto de prueba del RFC 4226
assert [hotp(S, c) for c in range(3)] == ["755224", "287082", "359152"]       # vectores OFICIALES
totp = lambda t, paso=30, d=8: hotp(S, t // paso, d)
assert totp(59) == "94287082" and totp(1111111109) == "07081804"              # vectores del RFC 6238 (SHA-1)

import base64, json
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def firmar(carga, clave):
    cab = b64(b'{"alg":"HS256","typ":"JWT"}'); pay = b64(json.dumps(carga, separators=(",", ":"), sort_keys=True).encode())
    return f"{cab}.{pay}." + b64(hmac.new(clave, f"{cab}.{pay}".encode(), hashlib.sha256).digest())

def verificar(token, clave):
    cab, pay, fir = token.split(".")
    if json.loads(base64.urlsafe_b64decode(cab + "=" * (-len(cab) % 4)))["alg"] != "HS256":
        raise ValueError("algoritmo no permitido")                 # NUNCA elijas el algoritmo segun lo que dice el token
    esperada = b64(hmac.new(clave, f"{cab}.{pay}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(fir, esperada):
        raise ValueError("firma invalida")
    return json.loads(base64.urlsafe_b64decode(pay + "=" * (-len(pay) % 4)))

t = firmar({"sub": "ana", "rol": "usuario"}, b"clave")
assert verificar(t, b"clave")["sub"] == "ana"
cab_none = b64(b'{"alg":"none","typ":"JWT"}')
for malo in (f"{cab_none}.{t.split('.')[1]}.", t[:-2] + "AA"):
    try: verificar(malo, b"clave"); assert False
    except ValueError: pass                                         # "alg: none" y firma alterada: rechazados
```

## C.3 Vulnerabilidades web: OWASP Top 10
La lista **OWASP Top 10** (edición 2021; consulta si hay una más reciente) es el vocabulario común. Cómo se prevé cada una, **en código**:

| Categoría | Ejemplo | Defensa (y dónde la practicas) |
|---|---|---|
| **A01 Control de acceso roto** | Cambiar `/pedidos/123` por `/pedidos/124` y ver el de otro (IDOR) | **Autorizar en el servidor, en cada petición, por objeto**; denegar por defecto |
| **A02 Fallos criptográficos** | Contraseñas con MD5, secretos en claro, HTTP | Hash lento, TLS, gestión de claves (C.2) |
| **A03 Inyección** | SQL: `' OR '1'='1`; comandos; XSS | **Consultas parametrizadas** (`consulta_segura`), escapado contextual (`escapar_html`, `escapar_like`), evitar `shell=True` |
| **A04 Diseño inseguro** | Sin límites de intentos, flujos que se pueden saltar | Modelado de amenazas; límites (`LimitadorLogin`) |
| **A05 Configuración insegura** | Cabeceras ausentes, credenciales por defecto, *debug* en producción | `auditar_cabeceras`, *hardening*, IaC revisada |
| **A06 Componentes vulnerables** | Dependencias con CVE conocidos | Inventario (SBOM), `pip-audit`/Dependabot/Trivy ⚠️, actualizar |
| **A07 Fallos de autenticación** | Fuerza bruta, sesiones sin caducar | MFA, bloqueo progresivo, tokens con `exp`, rotación |
| **A08 Integridad de software y datos** | Dependencias/artefactos manipulados, deserialización insegura | Firmas, *lockfiles*, **nunca** `pickle` de fuentes no confiables |
| **A09 Registro y monitoreo insuficientes** | Un ataque pasa semanas sin detectarse | Registros de seguridad, alertas, registro encadenado (`CadenaAuditoria`) |
| **A10 SSRF** | El servidor descarga una URL elegida por el atacante (`http://169.254.169.254/…`, el servicio de metadatos de la nube) | Lista de destinos permitidos, bloquear IP internas, sin redirecciones ciegas |

**Rutas y archivos:** el ataque de **recorrido de directorios** (`../../etc/passwd`) se evita **normalizando y comprobando que el resultado queda dentro de la base** (`ruta_segura`), cuidando el truco del prefijo (`/srv/datos-secretos` empieza por `/srv/datos`) y los bytes nulos. **Cookies** de sesión: `HttpOnly`, `Secure`, `SameSite`. **CSRF**: tokens o `SameSite`. **CORS**: no uses `*` con credenciales. **CSP**: reduce el daño del XSS.

```python
import posixpath, sqlite3

def ruta_segura(base, pedida):
    if "\x00" in pedida: raise PermissionError("nulo")
    s = pedida.replace("\\", "/")
    if s.startswith("/"): raise PermissionError("absoluta")
    b = posixpath.normpath(base); dest = posixpath.normpath(posixpath.join(b, s))
    if dest != b and not dest.startswith(b.rstrip("/") + "/"): raise PermissionError("fuera")
    return dest

assert ruta_segura("/srv/datos", "a/../b.txt") == "/srv/datos/b.txt"
for ataque in ("../etc/passwd", "a/../../etc", "/etc/passwd", "../datos-secretos/clave", "a\x00.txt"):
    try: ruta_segura("/srv/datos", ataque); assert False, ataque
    except PermissionError: pass
# Un chequeo ingenuo con startswith sin separador es vulnerable: "/srv/datos-secretos".startswith("/srv/datos") es True.
assert "/srv/datos-secretos".startswith("/srv/datos")

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE u (id INTEGER PRIMARY KEY, nombre TEXT)"); con.executemany("INSERT INTO u (nombre) VALUES (?)", [("ana",), ("beto",)])
entrada = "x' OR '1'='1"
inseguro = con.execute("SELECT * FROM u WHERE nombre = '" + entrada + "'").fetchall()
seguro = con.execute("SELECT * FROM u WHERE nombre = ?", (entrada,)).fetchall()
assert len(inseguro) == 2 and seguro == []                        # concatenar = inyeccion; parametrizar = dato
```

## C.4 Cadena de suministro, secretos y DevSecOps
**Shift left**: mover la seguridad al principio del ciclo. En el pipeline de CI ⚠️ (no ejecutado aquí):
1. **Detección de secretos** en cada *commit* (`detectar_secretos` del Lab 3 reconoce claves de AWS, tokens de GitHub, cabeceras de claves privadas y valores de **alta entropía** asignados a nombres sospechosos; herramientas reales: gitleaks, trufflehog, GitHub secret scanning). **Si un secreto llega al repositorio, se da por comprometido: se rota** (borrar el *commit* no basta).
2. **SAST** (análisis estático): Semgrep, CodeQL, Bandit (Python) — buscan patrones inseguros en el código.
3. **SCA** (dependencias): `pip-audit`, Dependabot, Trivy, Grype; genera un **SBOM** (CycloneDX/SPDX).
4. **DAST** (análisis dinámico contra la app en ejecución): OWASP **ZAP** ⚠️ en un entorno de pruebas; **Burp Suite** ⚠️ para pruebas manuales (proxy interceptor, *repeater*, *intruder*) **solo con autorización**.
5. **Escaneo de imágenes y de IaC** (Trivy, Checkov, tfsec) antes de desplegar.
6. **Firmas y procedencia** de artefactos (Sigstore/cosign, SLSA) para la integridad de la cadena de suministro.

**Gestión de secretos con Vault** ⚠️: en vez de variables de entorno estáticas, un almacén centralizado con **políticas** de acceso, **secretos dinámicos** (credenciales de base de datos generadas por petición y con caducidad), cifrado como servicio y auditoría. Principios: **rotación**, **mínimo privilegio**, **sin secretos en imágenes ni repositorios**, **identidad de carga de trabajo** (OIDC) en lugar de claves de larga duración.

**Registro a prueba de manipulación**: `CadenaAuditoria` encadena cada entrada al hash de la anterior: alterar, borrar o reordenar una entrada **rompe la cadena desde ese punto** (y un atacante tendría que recalcular todo lo posterior). Límite que debes conocer (y el test lo documenta): **truncar el final** no se detecta; por eso el último hash se **ancla** periódicamente fuera del sistema (otro servidor, un sello de tiempo).

```python
import hashlib

class Cadena:
    def __init__(self): self.e = []
    def agregar(self, t):
        previo = self.e[-1][1] if self.e else "0" * 64
        self.e.append([t, hashlib.sha256((previo + "|" + t).encode()).hexdigest()])
    def verificar(self):
        previo = "0" * 64
        for i, (t, h) in enumerate(self.e):
            if hashlib.sha256((previo + "|" + t).encode()).hexdigest() != h: return i
            previo = h
        return None

c = Cadena()
for t in ["login ana", "lee informe", "borra informe", "logout ana"]: c.agregar(t)
assert c.verificar() is None
c.e[1][0] = "no hizo nada"                      # un atacante edita el segundo evento...
assert c.verificar() == 1                        # ...y se detecta en esa misma posicion
c.e[1][0] = "lee informe"; c.e.pop()             # restaura y trunca el final
assert c.verificar() is None                     # LIMITE: truncar el final no se detecta sin un ancla externa
```

## C.5 Respuesta a incidentes y práctica
- **Ciclo**: preparación → detección → contención → erradicación → recuperación → lecciones (postmortem sin culpa: [plantilla](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md)).
- **Registros y alertas**: autenticaciones fallidas, cambios de privilegios, accesos fuera de horario; correlacionados y con un *runbook*.
- **Práctica**: **PortSwigger Web Security Academy** (gratis, la mejor ruta de aprendizaje web), **OWASP Juice Shop**, **CTFs** (picoCTF, Hack The Box), **CS 161** (Berkeley: seguridad de memoria, criptografía, web, redes).

## C.6 Proyecto de la Ruta C: «securizar de verdad un servicio»
Toma el servicio del proyecto de la Fase 4 o 5 y entrega: (1) **modelo de amenazas** con diagrama, fronteras de confianza y tabla STRIDE priorizada; (2) autenticación con **hash lento, TOTP y bloqueo progresivo**; (3) tokens firmados con *allowlist* de algoritmo, `exp` y rotación; (4) **cabeceras** auditadas y CSP; (5) pipeline con **gitleaks + SAST + SCA + escaneo de imagen** ⚠️ que **falle** ante un hallazgo grave; (6) **registro de auditoría encadenado** con ancla; (7) informe de **pruebas dirigidas** (con herramientas ⚠️ y solo sobre tu propio servicio) con cada hallazgo, su severidad, su corrección y la prueba que evita su regreso.

**Cierre de la Ruta C.** [ ] Lab 3 en verde (los vectores RFC pasan) · [ ] sé hacer un modelo de amenazas STRIDE · [ ] sé por qué `==` no sirve para comparar firmas y por qué `alg: none` es un fallo clásico · [ ] puedo explicar y prevenir las diez categorías de OWASP · [ ] mi pipeline **bloquea** los secretos y las dependencias vulnerables.

---

# RUTA D — Frontend/Mobile avanzado y WebAssembly

> **Idea central:** *el usuario percibe milisegundos y estados.* Un frontend avanzado no es «más componentes»: es **un modelo de estado predecible, renderizado eficiente, rendimiento medido en el dispositivo del usuario y accesibilidad desde el diseño**.

## D.1 Arquitectura de interfaces
- **Estado como fuente de verdad única** y la UI como **función del estado** (`UI = f(estado)`). Separa **estado del servidor** (caché de datos remotos: reintento, invalidación, *stale-while-revalidate*) de **estado de la interfaz** (modal abierto, pestaña activa) y de **estado de la URL**.
- **Flujo de datos unidireccional** (eventos hacia arriba, datos hacia abajo; patrón *Redux/Elm*): `(estado, acción) → nuevo estado` con funciones puras, **fáciles de probar** sin navegador.
- **Componentes** pequeños, composables y con una **API clara**; evita el *prop drilling* masivo con contexto o un almacén.
- **Renderizado**: **CSR** (en el cliente), **SSR** (en el servidor, mejor primer pintado y SEO), **SSG** (estático), **hidratación parcial / *islands*** y **streaming**. No hay ganador universal: elige por contenido (¿cambia por usuario?), SEO y presupuesto de rendimiento.
- **TypeScript** ⚠️ (tipado estático): detecta clases enteras de errores y documenta contratos; modela estados con **uniones discriminadas** (`{estado:'cargando'} | {estado:'ok', datos} | {estado:'error', error}`) para hacer **imposibles** los estados imposibles.

## D.2 Rendimiento web (Core Web Vitals)
Se mide en **usuarios reales** (campo) y en laboratorio (Lighthouse ⚠️). Umbrales «bueno» vigentes al escribir esto (verifica en *web.dev*):
| Métrica | Mide | Bueno |
|---|---|---|
| **LCP** (*Largest Contentful Paint*) | Cuándo aparece el contenido principal | ≤ 2,5 s |
| **INP** (*Interaction to Next Paint*) | Latencia de respuesta a las interacciones (sustituyó a FID en 2024) | ≤ 200 ms |
| **CLS** (*Cumulative Layout Shift*) | Estabilidad visual (saltos de diseño) | ≤ 0,1 |

Palancas: **menos JavaScript** (partición de código, *tree-shaking*, cargar bajo demanda), **imágenes** modernas con tamaño reservado y `loading="lazy"`, **fuentes** con `font-display`, **caché** con cabeceras (Fase 5) y CDN, **precarga** de lo crítico, evitar **trabajos largos** en el hilo principal (>50 ms: partir, `requestIdleCallback`, **Web Workers**), y reducir **reflows**. Fija un **presupuesto de rendimiento** (p. ej. ≤ 170 kB de JS comprimido en móvil de gama media) y haz que el CI **falle** si se supera.

## D.3 DOM virtual y reconciliación
Manipular el DOM real es caro; los *frameworks* (React, Vue…) describen la UI como un **árbol ligero** (DOM virtual), calculan la **diferencia** entre el árbol anterior y el nuevo y aplican solo los **parches** mínimos. El Lab 5 lo implementa:
- Nodos: texto (`str`) o `(etiqueta, atributos, hijos)`; un nodo se identifica por su **ruta** (índices de hijo desde la raíz).
- `diff(viejo, nuevo)`: si cambia la **etiqueta** o el tipo de nodo → `reemplazar` (no se intenta reutilizar); si es la misma → parches de **atributos** y se **recurre en los hijos por posición**; los hijos nuevos sobrantes se **insertan** y los viejos sobrantes se **eliminan empezando por el último** (para que los índices pendientes no se desplacen).
- Propiedad fundamental, verificada con 500 árboles aleatorios: **`aplicar(a, diff(a, b)) == b`**.
- **Listas con `key`** (`diff_con_claves`): comparar por posición es un desastre al insertar al principio (todo parece haber cambiado). Con claves estables se identifica cada elemento; los que **no** hay que mover son los de la **subsecuencia creciente más larga** de posiciones antiguas: mover el último al principio de 4 elementos mueve **1**, no 4. (El mismo problema de LIS que en las entrevistas.)

```python
import copy, random

def diff(v, n, ruta=()):
    if isinstance(v, str) or isinstance(n, str):
        return [] if v == n else [("reemplazar", ruta, n)]
    if v[0] != n[0]:
        return [("reemplazar", ruta, n)]
    p = [("poner", ruta, k, n[1][k]) for k in sorted(n[1]) if v[1].get(k, object()) != n[1][k]]
    p += [("quitar", ruta, k) for k in sorted(v[1]) if k not in n[1]]
    for i in range(min(len(v[2]), len(n[2]))):
        p += diff(v[2][i], n[2][i], ruta + (i,))
    p += [("insertar", ruta, h) for h in n[2][len(v[2]):]]
    p += [("eliminar", ruta, i) for i in range(len(v[2]) - 1, len(n[2]) - 1, -1)]
    return p

def aplicar(a, parches):
    a = copy.deepcopy(a)
    for t, ruta, *res in parches:
        if t == "reemplazar":
            if not ruta: a = copy.deepcopy(res[0]); continue
            nodo = a
            for i in ruta[:-1]: nodo = nodo[2][i]
            nodo[2][ruta[-1]] = copy.deepcopy(res[0])
            continue
        nodo = a
        for i in ruta: nodo = nodo[2][i]
        if t == "poner": nodo[1][res[0]] = res[1]
        elif t == "quitar": del nodo[1][res[0]]
        elif t == "insertar": nodo[2].append(copy.deepcopy(res[0]))
        elif t == "eliminar": del nodo[2][res[0]]
    return a

rnd = random.Random(3)
def arbol(prof):
    if prof == 0 or rnd.random() < 0.3: return rnd.choice("abc")
    return (rnd.choice(["div", "p"]), {rnd.choice("xy"): rnd.randint(0, 2) for _ in range(rnd.randint(0, 2))}, [arbol(prof - 1) for _ in range(rnd.randint(0, 3))])
for _ in range(300):
    a, b = arbol(3), arbol(3)
    assert aplicar(a, diff(a, b)) == b                 # la propiedad central: el parche reconstruye el nuevo arbol
    assert diff(a, a) == []
v = ("div", {}, [("p", {}, [f"fila {i}"]) for i in range(100)])
n = ("div", {}, [("p", {}, [f"fila {i}" if i != 57 else "CAMBIO"]) for i in range(100)])
assert diff(v, n) == [("reemplazar", (57, 0), "CAMBIO")]       # cambiar 1 de 100 filas = 1 parche
```

## D.4 WebAssembly: una máquina virtual en el navegador
**WebAssembly (Wasm)** ⚠️ es un **formato binario de instrucciones** para una **máquina virtual de pila** con memoria lineal, ejecutable en navegadores y fuera de ellos (WASI). Claves conceptuales:
- **Compilas** desde Rust, C/C++, Go, etc. a `.wasm`; el navegador lo **valida** (tipos de pila coherentes) y lo ejecuta casi a velocidad nativa dentro de un **sandbox**: sin acceso al sistema salvo lo que **importes** explícitamente.
- Se comunica con JavaScript mediante **importaciones/exportaciones**; los datos complejos viajan por la **memoria lineal** (un `ArrayBuffer`), no como objetos.
- **Cuándo sí**: cómputo intensivo y predecible (procesamiento de imagen/audio/vídeo, criptografía, simulación, códecs, portar bibliotecas existentes). **Cuándo no**: manipular el DOM (cruzar la frontera JS↔Wasm cuesta) o lógica de negocio normal.
- El Lab 5 te da la base: **un compilador a bytecode de pila y su máquina virtual** con operaciones aritméticas, saltos, llamadas y **límites de ejecución** (`max_pasos`, `max_profundidad` → `LimiteExcedido`): exactamente las ideas de «combustible» (*fuel/gas*) con que se ejecuta código no confiable de forma segura.

```python
import re

def compilar(src):
    t = re.findall(r"\d+|[()+\-*/]", src); i = 0; code = []
    def expr(minp=0):
        nonlocal i
        atom()
        while i < len(t) and t[i] in "+-*/":
            p = 1 if t[i] in "+-" else 2
            if p < minp: break
            op = t[i]; i += 1; expr(p + 1); code.append(({"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV"}[op],))
    def atom():
        nonlocal i
        if t[i] == "(":
            i += 1; expr(); i += 1
        else:
            code.append(("PUSH", int(t[i]))); i += 1
    expr()
    return code

def ejecutar(code, combustible=10_000):
    pila = []
    for ins in code:
        combustible -= 1
        if combustible < 0: raise RuntimeError("sin combustible")
        if ins[0] == "PUSH": pila.append(ins[1])
        else:
            b, a = pila.pop(), pila.pop()
            pila.append({"ADD": a + b, "SUB": a - b, "MUL": a * b, "DIV": a // b if b else 0}[ins[0]])
    return pila.pop()

assert compilar("1+2*3") == [("PUSH", 1), ("PUSH", 2), ("PUSH", 3), ("MUL",), ("ADD",)]   # notacion postfija: la pila no necesita parentesis
assert ejecutar(compilar("1+2*3")) == 7 and ejecutar(compilar("(1+2)*3")) == 9
assert ejecutar(compilar("10-3-2")) == 5                                                    # asociatividad por la izquierda
try: ejecutar(compilar("1+" * 50 + "1"), combustible=10); assert False
except RuntimeError: pass                                                                    # el combustible acota la ejecucion
```

## D.5 Móvil
- **Opciones**: **nativo** (Swift/SwiftUI en iOS, Kotlin/Jetpack Compose en Android) = máximo acceso y rendimiento, dos bases de código; **multiplataforma** (React Native, Flutter ⚠️) = una base, con compromisos; **PWA** = sin tienda, capacidades limitadas. Decide por equipo, requisitos de dispositivo y presupuesto.
- **Restricciones propias**: batería, memoria, red intermitente, ciclo de vida (la app se suspende y se mata), distintos tamaños y entradas táctiles, tiendas de aplicaciones y su revisión, **actualizaciones lentas** (versiones antiguas conviviendo con tu API: **versiona y no rompas contratos**, Fase 4).
- **Offline-first**: la app funciona sin red, guarda localmente y **sincroniza** después. Los conflictos se resuelven con las herramientas de la Fase 5 (LWW, vectores de versiones, CRDTs). Reintentos con **backoff + jitter** y operaciones **idempotentes** (clave de idempotencia): el móvil pierde la red a mitad de una petición constantemente.
- **Seguridad móvil**: almacenamiento seguro (Keychain/Keystore), *certificate pinning* con cuidado, nada de secretos en el binario (se extraen), y la verificación de compras/permisos **siempre en el servidor**.

## D.6 Accesibilidad e internacionalización
- **Accesibilidad (WCAG)** no es un extra: **HTML semántico** (`<button>`, no `<div onclick>`), etiquetas de formulario, **contraste** suficiente (4,5:1 para texto normal), **navegación por teclado** completa con foco visible, texto alternativo, anuncios para lectores de pantalla (ARIA solo cuando no basta lo semántico), respetar `prefers-reduced-motion`. Prueba con teclado y un lector de pantalla ⚠️, y automatiza lo posible (axe).
- **i18n/l10n**: no concatenes cadenas traducibles, usa formateadores de fecha/número/plural del idioma (`Intl`), prevé textos más largos y escritura de derecha a izquierda.

## D.7 Proyecto de la Ruta D: «una aplicación con presupuesto de rendimiento»
Construye una aplicación (web o PWA) con **lista grande con *keys***, estado predecible (un reductor probado con `unittest`/Jest ⚠️), **modo offline** con sincronización idempotente, **un módulo pesado en Wasm** ⚠️ (o en un Worker) y **accesibilidad verificada**. Entregables: medidas de **LCP/INP/CLS** antes y después de cada optimización, presupuesto de rendimiento aplicado en CI ⚠️, informe de accesibilidad con las correcciones, y el reductor/lógica de dominio **independiente del framework** (testable en Python o JS puro).

**Cierre de la Ruta D.** [ ] Lab 5 en verde (parser, VM y DOM virtual) · [ ] sé explicar la reconciliación con claves y por qué la LIS minimiza los movimientos · [ ] he medido Core Web Vitals reales y mejorado una métrica con evidencia · [ ] sé cuándo Wasm **sí** y **no** vale la pena · [ ] mi aplicación se maneja entera con teclado.

---

## Errores típicos de este módulo
| Error | Ruta | Qué hacer |
|---|---|---|
| Optimizar sin perfilar; «sé dónde está el cuello de botella» | A | Medir, perfilar, cambiar una cosa a la vez |
| Reportar la media de latencias | A | Percentiles y histogramas; corregir omisión coordinada |
| Asumir que un `recv` devuelve un mensaje completo | A | Enmarcar con longitud y acumular el resto |
| Estandarizar con todos los datos antes de dividir | B | Ajustar con entrenamiento, aplicar a prueba (fuga) |
| Presumir 99 % de exactitud con clases desbalanceadas | B | Recall, precisión, PR-AUC, matriz de confusión |
| Sin línea base | B | Compara con la media/un modelo trivial primero |
| Usar `==` para comparar firmas/MACs | C | `hmac.compare_digest` |
| Aceptar el algoritmo que declara el token | C | *Allowlist* de algoritmos en el servidor |
| Concatenar entradas en SQL/HTML/rutas | C | Parametrizar, escapar por contexto, normalizar y comprobar la base |
| Secretos en el repositorio «solo un momento» | C | Detección previa al *commit* y **rotación** si se filtró |
| Probar seguridad en sistemas ajenos | C | Solo laboratorios o autorización escrita |
| Comparar listas por índice en la UI | D | `key` estable y diff con claves |
| Poner lógica pesada en el hilo principal | D | Workers, Wasm, partir tareas |
| Optimizar sin presupuesto ni medición en dispositivos reales | D | Core Web Vitals de campo + CI con presupuesto |
| `<div>` clicable en vez de `<button>` | D | HTML semántico, teclado y foco |

## Ejercicios guiados
1. **A · Mide y corrige.** Genera 10 000 tiempos de servicio con un bloqueo de 2 s. Calcula p50/p99/p99.9 con y sin `omision_coordinada` y explica la diferencia. Repite con un histograma `HistogramaLog` y comprueba que el error relativo del p99 ≤ 1 %.
2. **A · Un protocolo propio.** Define un mensaje `{1: id, 2: nombre, 3: [puntos], 4: {mensaje anidado}}`, codifícalo y decodifícalo con el Lab 4. Añade un campo nuevo (`5`) y comprueba que un decodificador antiguo **lo ignora** sin romperse. ¿Qué pasaría si reutilizas el número 3 con otro tipo?
3. **A · Perfil real ⚠️.** Perfila un script Python con `cProfile` (o `py-spy`) y reduce su tiempo a la mitad cambiando **una** cosa a la vez; anota cada medida.
4. **B · Gradiente a mano.** Deriva el gradiente de la entropía cruzada con sigmoide y comprueba con `gradiente_numerico` que es `(p − y)·x`.
5. **B · Fuga deliberada.** Crea un conjunto donde una variable contenga la respuesta (p. ej. «cancelado_el_mes_siguiente»). Observa la exactitud «perfecta» y explica por qué es inservible en producción.
6. **B · Deriva.** Simula 10 semanas de datos con una media que se desplaza 0,1 por semana y calcula el PSI semanal frente a entrenamiento: ¿en qué semana cruza 0,25?
7. **C · STRIDE.** Dibuja el DFD de una API con base de datos y pasarela de pago, enumera con `modelo_amenazas` las amenazas aplicables, prioriza las 5 mayores con `nivel_riesgo` y propón el control de cada una.
8. **C · Rompe y arregla.** Escribe una función vulnerable a recorrido de rutas (`startswith` sin separador), crea 6 ataques que la rompan y corrígela hasta que `ruta_segura` pase los mismos ataques.
9. **D · Reconciliación.** Con `diff_con_claves`, simula insertar al principio, borrar al medio e invertir una lista de 10 elementos y cuenta los movimientos mínimos; compáralo con el número de parches por posición.
10. **D · Tu propia VM.** Extiende el compilador del Lab 5 con una instrucción nueva (p. ej. `%` o comparaciones encadenadas) y escribe 10 pruebas, incluidas las de error.

## Preguntas de entrevista
1. (A) ¿Por qué la latencia media no basta y qué es la omisión coordinada? ¿Cómo diseñas una prueba de carga honesta?
2. (A) ¿Cómo codifica protobuf un entero? ¿Por qué zigzag? ¿Cómo evoluciona un esquema sin romper clientes?
3. (A) ¿Cuándo es lock-free mejor que un mutex y cuál es su riesgo? ¿Qué es un buffer circular SPSC?
4. (B) Explica sesgo y varianza y cómo regularizas. ¿Qué es la fuga de datos? Da un ejemplo real.
5. (B) Tu modelo tiene 98 % de exactitud en fraude (1 % de casos). ¿Es bueno? ¿Qué mirarías?
6. (B) ¿Cómo detectas que un modelo en producción se degrada y qué haces?
7. (C) Dibuja el modelo de amenazas de un login con TOTP. ¿Qué ataques quedan?
8. (C) ¿Por qué un hash rápido no sirve para contraseñas? ¿Qué es la sal y qué es «rehash»?
9. (C) Explica `alg: none` y la comparación en tiempo constante. ¿Qué es SSRF y por qué es grave en la nube?
10. (D) ¿Qué hace el algoritmo de reconciliación y por qué importan las `key`? ¿Qué es el INP?
11. (D) ¿Cuándo usarías WebAssembly y cuándo no? ¿Cómo se ejecuta código no confiable de forma segura?
12. (Todas) Describe tu forma de «T»: dónde eres profundo, cómo lo demuestras y qué harías en los 90 primeros días de un empleo.

## Cierre del módulo
- [ ] He elegido **una** ruta profunda, con razones escritas en mi Cuaderno Técnico, y he hecho el recorrido corto de las otras tres.
- [ ] Los laboratorios de mi ruta (y el Lab 5 si es A o D) están en verde.
- [ ] Tengo un **proyecto de ruta** publicado con medidas, límites y una sección «qué no resolví».
- [ ] Puedo explicar mi ruta a alguien de otra ruta en 5 minutos, con un ejemplo con números.

⬅️ [Módulo 1 — Ingeniería con IA y LLMs](modulo_01.md) · ➡️ [Módulo 3 — Papers y entrevistas](modulo_03.md)
