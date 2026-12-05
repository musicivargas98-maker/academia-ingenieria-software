# Módulo 3 — Lectura de papers técnicos y preparación de entrevistas

| | |
|---|---|
| **Duración** | Semanas 9–16 en paralelo con la ruta (los papers: 1 sesión semanal; las entrevistas: práctica diaria corta). ≈ 85 h (25 h de papers + 60 h de entrevistas) |
| **Temas del campus (`index.html`)** | *Lectura de papers técnicos* (Cómo leer un paper en 3 pasadas · Dynamo y Raft · MapReduce y Spanner · Transformers) · *Preparación de entrevistas: coding, system design y STAR* (Live coding con patrones · System design · Conductual STAR · Negociación) |
| **Laboratorio** | [Lab 6 — Entrevistas de coding y herramientas](../../ejercicios/fase_06/lab06_entrevistas.py) (72 tests; **parte A**: 14 patrones de live coding, cada uno verificado contra fuerza bruta) |
| **Lecturas** | *Cracking the Coding Interview* (McDowell) · *The Pragmatic Programmer* (Hunt & Thomas) · *Staff Engineer* (Larson) · *Grokking the System Design Interview* o *System Design Interview* (Xu) · *Elements of Programming Interviews* · **Papers We Love** · los papers de la sección 1 · el artículo «How to Read a Paper» (S. Keshav) |
| **Plataformas** | **Pramp** (simulacros entre pares, gratis), **Interviewing.io** (simulacros con ingenieros), LeetCode/NeetCode/HackerRank (práctica), un compañero de estudio |
| **Prerrequisito** | Fases 1–5 (algoritmos y sistemas distribuidos) |

> **Mapa mental del módulo.** Dos habilidades que parecen distintas y son la misma: **entender en profundidad algo ajeno bajo presión de tiempo**. Un paper es una idea compleja comprimida; una entrevista es un problema que nunca viste, resuelto en 45 minutos delante de alguien. Ambas se entrenan con **método** (qué hacer en cada minuto), **práctica deliberada** (feedback inmediato sobre lo que te cuesta) y **verificación** (¿mi solución es correcta? ¿lo probé contra una versión obvia?).

> **Alcance honesto de lo verificado.** El Lab 6 y todos los bloques `python` se ejecutaron en verde (con solución de referencia y comparando cada patrón contra una versión de fuerza bruta). **Ningún laboratorio puede sustituir la práctica en voz alta con otra persona**: el cuello de botella real en una entrevista es **pensar y comunicar a la vez**, y eso solo se entrena con simulacros. Los consejos de **negociación** y de procesos de contratación son **orientaciones generales** (varían por empresa, país y nivel) y **no constituyen asesoría legal ni financiera**. Los nombres de plataformas y procesos pueden haber cambiado: comprueba la información vigente.

## Mapa de laboratorios

| Concepto | Dónde se practica | Qué comprobarás |
|---|---|---|
| Hash + una pasada; dos punteros | Lab 6 · `dos_suma`, `tres_suma`, `agua_atrapada` | Criterio de desempate, duplicados, comparación con fuerza bruta |
| Ventana deslizante y cola monótona | Lab 6 · `subcadena_sin_repetidos`, `ventana_minima`, `maximos_de_ventana`, `subarreglos_con_suma` | `O(n)` en vez de `O(n²)` |
| Intervalos y búsqueda sobre la respuesta | Lab 6 · `fusionar_intervalos`, `salas_necesarias`, `buscar_en_rotado`, `capacidad_minima_envio` | «Si puedo comprobarlo, puedo buscarlo binariamente» |
| Pila monótona, heaps | Lab 6 · `siguiente_mayor`, `k_mas_cercanos`, `MedianaMovil` | Estructuras para «el siguiente», «los k mejores», «la mediana en flujo» |
| Grafos | Lab 6 · `UnionFind`, `numero_de_islas`, `orden_de_cursos`, `camino_mas_corto` | Componentes, orden topológico, Dijkstra contra Bellman-Ford |
| Backtracking y programación dinámica | Lab 6 · `permutaciones`, `subconjuntos_con_suma`, `parentesis_generados`, `monedas_minimas`, `distancia_edicion`, `subsecuencia_creciente_mas_larga`, `robo_de_casas` | Generar vs. contar; subproblemas solapados |
| Estructuras de diseño | Lab 6 · `Trie`, `LRU` | Preguntas de «diseña una estructura» |
| Herramientas del capstone (módulo 4) | Lab 6 · parte B | Versionado semántico, changelog, ADRs, perfil de carga |

---

# PARTE I — Leer papers como ingeniero

## 1. Por qué leer papers y cómo hacerlo sin ahogarse

Los papers son la **fuente primaria** de las ideas que ya usas: Raft en `etcd`, Dynamo en Cassandra/DynamoDB, MapReduce en Hadoop/Spark, los Transformers en todo lo que sea IA generativa. Leerlos te da (1) el **problema original** y las alternativas descartadas (el *porqué*, que los blogs omiten), (2) vocabulario para **entrevistas de nivel senior** y (3) la capacidad de evaluar afirmaciones técnicas sin depender de resúmenes ajenos.

### 1.1 Método de tres pasadas (Keshav)
| Pasada | Tiempo | Qué haces | Qué obtienes |
|---|---|---|---|
| **1. Vistazo** | 5–10 min | Título, resumen, introducción, títulos de secciones, conclusiones, figuras y referencias; no leas los detalles | Las cinco C: **categoría** (¿qué tipo de paper?), **contexto** (¿qué otros trabajos?), **corrección** (¿parecen válidos los supuestos?), **contribuciones**, **claridad**. Decides si seguir |
| **2. Comprensión** | ≈ 1 h | Lee con cuidado **sin entrar en demostraciones**; anota en los márgenes; estudia figuras, tablas y ejes; marca referencias a leer | Puedes **resumir** el paper con sus pruebas a otra persona |
| **3. Reconstrucción** | 4–5 h (solo si es clave) | **Reimplementa mentalmente** el paper: ¿qué supuestos?, ¿qué pasaría si cambio uno?, ¿qué fallo no contempla? | Entiendes tan bien que puedes **atacarlo y reimplementarlo** |

**Para un ingeniero (no investigador), la mayoría de los papers merecen la 1.ª y la 2.ª pasada; solo los fundamentales (Raft, Dynamo) justifican la 3.ª, y la mejor 3.ª pasada es escribir código.** (Lo hiciste con Raft en la Fase 5.)

### 1.2 Plantilla de notas (media página por paper)
```
Paper: título, autores, año, lugar.        Problema: ¿qué dolor resuelve? (1-2 frases)
Idea clave: lo esencial en 3 frases.        Diseño: componentes y flujo de una petición.
Supuestos: modelo de fallos, red, escala.   Qué sacrifican (trade-offs) y por qué.
Evaluación: ¿qué miden? ¿qué NO miden?      Qué falla / limitaciones que reconocen y que no.
Qué usa hoy la industria (descendientes).   Una pregunta que me quedó. Una cosa que haría distinta.
```
**Regla de oro:** si no puedes explicarlo **sin mirar** en 5 minutos a alguien que no lo leyó, no lo entendiste: vuelve a la segunda pasada.

### 1.3 Banderas rojas al leer
Compara contra una **línea base débil**; evalúa en cargas **hechas a medida**; omite la **cola** (solo promedios); no dice qué ocurre ante **fallos parciales**; no publica **código ni datos**; extrapola resultados de escalas distintas. Los papers de sistemas de grandes empresas describen **un sistema que funcionó en su contexto**: no son recetas universales.

---

## 2. Los papers del campus, explicados con código

### 2.1 Dynamo (Amazon, SOSP 2007) — disponibilidad ante todo
**Problema.** Un carrito de compras que **nunca rechaza una escritura**, aunque haya fallos de nodos o de red. **Diseño.** Almacén clave-valor *sin líder* y de **consistencia eventual**: particionado con **hash consistente** (nodos virtuales), **replicación** en las `N` siguientes del anillo, **quórums configurables** (`R`, `W` con `R + W > N` para que lectura y escritura se solapen), **vectores de versiones** para detectar conflictos concurrentes (hermanos), **sloppy quorum + *hinted handoff*** (si un nodo de la lista no responde, otro lo reemplaza temporalmente y devuelve el dato después), **anti-entropía** con árboles de Merkle y **detección de pertenencia por rumores** (*gossip*). **Trade-off central:** acepta conflictos y los **traslada a la aplicación** (reconciliar el carrito: unir los artículos). Descendientes: Cassandra, Riak, DynamoDB (con diferencias importantes: el servicio gestionado no es el sistema del paper).

Ya implementaste las piezas en la Fase 5: Lab 1 (anillo), Lab 2 (vectores, quórum, read repair, anti-entropía). Una verificación aritmética de los quórums:

```python
from itertools import combinations

def solapan(n, r, w):
    """Todo conjunto de r nodos (lectura) y de w nodos (escritura) comparten al menos uno?"""
    nodos = range(n)
    return all(set(a) & set(b) for a in combinations(nodos, r) for b in combinations(nodos, w))

assert solapan(3, 2, 2)                       # R + W = 4 > 3: la lectura siempre ve la ultima escritura confirmada
assert not solapan(3, 1, 1)                   # R + W = 2 <= 3: se puede leer un dato viejo
assert not solapan(5, 2, 3) and solapan(5, 2, 4)           # 5 no es > 5; 6 si lo es
assert all(solapan(n, r, w) == (r + w > n) for n in range(1, 6) for r in range(1, n + 1) for w in range(1, n + 1))
# Y su costo: con W = N una sola caida bloquea las escrituras; con W = 1 bastan pero pierdes durabilidad percibida.
```

### 2.2 MapReduce (Google, OSDI 2004) — procesar datos enormes sin saber de concurrencia
**Problema.** Escribir programas distribuidos para procesar terabytes exigía manejar partición, fallos y balanceo cada vez. **Idea.** El programador escribe dos funciones: **`map(clave, valor) → lista de (clave2, valor2)`** y **`reduce(clave2, lista de valores) → resultado`**; el sistema se encarga de **partir la entrada, programar tareas, mover datos (*shuffle*), reintentar tareas fallidas y lanzar copias de las tareas lentas** (*backup tasks*, contra los rezagados). **Por qué funciona:** las funciones son **deterministas y sin efectos laterales**, así que **reejecutarlas es seguro** (idempotencia, Fase 5). **Limitaciones:** orientado a lotes y a disco; las iteraciones (ML, grafos) son lentas → Spark guarda datos en memoria. El `map_reduce` del Lab 4 reproduce el modelo; su propiedad esencial es que **el resultado no depende del número de particiones**.

```python
import hashlib
from collections import defaultdict

def map_reduce(entradas, mapa, reducir, particiones=3):
    partes = [defaultdict(list) for _ in range(particiones)]
    for e in entradas:
        for k, v in mapa(e):
            h = int(hashlib.sha256(str(k).encode()).hexdigest(), 16)       # hash ESTABLE (el de Python cambia entre procesos)
            partes[h % particiones][k].append(v)
    return {k: reducir(k, vs) for p in partes for k, vs in sorted(p.items(), key=lambda kv: str(kv[0]))}

docs = ["a b a", "b c", "a c c c"]
cuenta = lambda p: map_reduce(docs, lambda d: [(w, 1) for w in d.split()], lambda k, v: sum(v), p)
assert cuenta(1) == cuenta(2) == cuenta(7) == {"a": 3, "b": 2, "c": 4}        # da igual cuantos "trabajadores" haya
# Indice invertido: el "hola mundo" de la busqueda.
paginas = {1: "gato perro", 2: "perro pez"}
indice = map_reduce(paginas.items(), lambda kv: [(w, kv[0]) for w in kv[1].split()], lambda k, ids: sorted(set(ids)))
assert indice == {"gato": [1], "perro": [1, 2], "pez": [2]}
```

### 2.3 Raft (Ongaro y Ousterhout, USENIX ATC 2014) — consenso comprensible
**Problema.** Paxos es correcto pero notoriamente difícil de entender e implementar; los sistemas reales acababan con variantes mal especificadas. **Idea.** Descomponer el consenso en **tres subproblemas**: **elección de líder** (términos, votos, *timeouts* aleatorios), **replicación del log** (el líder impone su log; *AppendEntries* con comprobación de consistencia) y **seguridad** (un líder solo puede ser elegido si su log está **al menos tan actualizado** como el de la mayoría; y **solo se confirman por conteo de réplicas las entradas del término actual**: la **Figura 8** del paper muestra por qué). Sobre ello, **cambios de membresía** y **compactación con instantáneas**. **Qué sacrifica:** un único líder es cuello de botella de escritura (se mitiga particionando en muchos grupos Raft: *multi-raft*). **Dónde vive:** `etcd` (y por tanto Kubernetes), Consul, CockroachDB, TiKV. Tu Lab 3 de la Fase 5 es la tercera pasada: **si pasaste la simulación con caos y sabes explicar sus cuatro invariantes, ya leíste Raft de verdad.**

### 2.4 Spanner (Google, OSDI 2012) — consistencia externa a escala planetaria
**Problema.** Una base de datos global con **transacciones ACID** y **consistencia externa** (si la transacción T1 termina antes de que empiece T2, T2 ve a T1 en cualquier lugar del mundo). **Idea.** **TrueTime**: una API de reloj que devuelve **un intervalo** `[antes, después]` que **garantiza** contener la hora real (relojes atómicos y GPS en cada centro de datos, con incertidumbre ε de unos pocos milisegundos). **Commit wait:** una transacción elige su marca de tiempo `s` y **espera a que `s` esté segura en el pasado** (hasta que `ahora.antes > s`) antes de hacerse visible: así, ninguna transacción posterior puede obtener una marca anterior. Sobre ello, **Paxos por grupo de réplicas**, **2PC entre grupos** y lecturas sin bloqueo en instantáneas. **Trade-off:** pagas **latencia de escritura ≈ 2ε** a cambio de ordenar sin coordinar a cada lectura. **Mensaje clave:** se puede comprar consistencia con **mejores relojes** en lugar de más mensajes.

```python
import random

# TrueTime en miniatura: reloj con incertidumbre eps. "ahora()" devuelve un intervalo que contiene SIEMPRE la hora real.
class TrueTime:
    def __init__(self, eps, rnd):
        self.eps, self.rnd, self.real = eps, rnd, 0.0
    def ahora(self):
        sesgo = self.rnd.uniform(-self.eps, self.eps)          # el reloj local se equivoca, pero acotado por eps
        medido = self.real + sesgo
        return medido - self.eps, medido + self.eps            # (antes, despues): contiene a `real`
    def avanzar(self, dt): self.real += dt

def confirmar(tt, mensajes):
    """Elige s = ahora().despues y ESPERA a que ahora().antes > s (commit wait). Devuelve (s, espera)."""
    s = tt.ahora()[1]
    t0 = tt.real
    while tt.ahora()[0] <= s:
        tt.avanzar(0.0005)                                      # esperando
    mensajes.append(s)
    return s, tt.real - t0

rnd = random.Random(4); tt = TrueTime(eps=0.007, rnd=rnd)
marcas = []
for _ in range(50):
    _, espera = confirmar(tt, marcas)
    assert espera <= 4 * 0.007 + 0.002                          # la espera esta acotada por ~2*eps (no crece sin limite)
    tt.avanzar(rnd.uniform(0, 0.01))
assert marcas == sorted(marcas) and len(set(marcas)) == len(marcas)   # las marcas respetan el orden real de los commits
```

### 2.5 *Attention Is All You Need* (Vaswani et al., NeurIPS 2017) — el Transformer
**Problema.** Los modelos de secuencias (RNN/LSTM) procesan token a token, lo que impide paralelizar el entrenamiento y dificulta las dependencias largas. **Idea.** Sustituir la recurrencia por **atención**: cada posición calcula un **promedio ponderado** de todas las demás, con pesos dados por la similitud entre una **consulta** `Q` y unas **claves** `K`, y aplicados a unos **valores** `V`:

```
Atención(Q, K, V) = softmax( Q·Kᵀ / √d_k ) · V
```
El factor `1/√d_k` evita que los productos punto crezcan con la dimensión y saturen el *softmax*. **Atención multi-cabeza**: varias atenciones en paralelo con proyecciones distintas. Como no hay recurrencia, se añaden **codificaciones posicionales**. El **decodificador** usa una **máscara causal** (cada posición solo ve las anteriores) para generar texto token a token. **Coste:** `O(n²)` en la longitud de la secuencia (de ahí el interés por ventanas y atenciones eficientes). Es la arquitectura base de los LLM del módulo 1.

```python
import math

def softmax(v):
    m = max(v); e = [math.exp(x - m) for x in v]; s = sum(e)
    return [x / s for x in e]

def atencion(Q, K, V, causal=False):
    dk = len(K[0]); salida, pesos = [], []
    for i, q in enumerate(Q):
        puntajes = [sum(a * b for a, b in zip(q, k)) / math.sqrt(dk) for k in K]
        if causal:
            puntajes = [p if j <= i else -1e9 for j, p in enumerate(puntajes)]     # la posicion i NO ve el futuro
        w = softmax(puntajes); pesos.append(w)
        salida.append([sum(w[j] * V[j][c] for j in range(len(V))) for c in range(len(V[0]))])
    return salida, pesos

Q = K = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
V = [[10.0, 0.0], [0.0, 10.0], [5.0, 5.0]]
_, w = atencion(Q, K, V)
assert all(abs(sum(fila) - 1) < 1e-12 for fila in w)                 # cada fila es una distribucion de probabilidad
salida, wc = atencion(Q, K, V, causal=True)
assert wc[0][1] < 1e-9 and wc[0][2] < 1e-9 and abs(wc[0][0] - 1) < 1e-9     # el primer token solo se atiende a si mismo
assert abs(salida[0][0] - 10.0) < 1e-6                                       # asi que su salida es exactamente V[0]
assert all(abs(x) < 1e-9 for x in wc[1][2:])                                  # el 2.o no ve al 3.o
_, igual = atencion([[0, 0]], [[1, 1], [2, 2], [3, 3]], [[1, 0]] * 3)
assert all(abs(p - 1 / 3) < 1e-12 for p in igual[0])                          # consulta nula: atencion uniforme
```

### 2.6 Otros papers que te recomiendo (en orden)
1. **«Time, Clocks, and the Ordering of Events in a Distributed System»** (Lamport, 1978): relojes lógicos; 8 páginas que cambiaron el campo.
2. **«The Google File System»** y **«Bigtable»**: almacenamiento masivo y datos con esquema flexible.
3. **«Paxos Made Simple»** (Lamport) y **«In Search of an Understandable Consensus Algorithm»** (el de Raft; léelos juntos).
4. **«Kafka: a Distributed Messaging System for Log Processing»**: el log como abstracción central.
5. **«The Log: What every software engineer should know…»** (Kreps; artículo).
6. **«Dapper»** (trazas distribuidas) y **«Large-scale cluster management at Google with Borg»**: precedentes de OpenTelemetry y Kubernetes.
7. **«Why Do Computers Stop and What Can Be Done About It?»** (Gray) y **«A Critique of ANSI SQL Isolation Levels»**: fallos y aislamiento.
8. **«ImageNet Classification with Deep CNNs»**, **«BERT»**, **«Language Models are Few-Shot Learners»** si sigues la Ruta B.
9. **Postmortems públicos** (AWS, GitHub, Cloudflare, Google): son papers de ingeniería de fiabilidad.

**Rutina semanal:** 1 paper, 3 pasadas según importancia, media página de notas en tu Cuaderno Técnico, y **una explicación de 5 minutos a otra persona** (o a una grabación). Una vez al mes, un **club de lectura** (Papers We Love tiene grupos locales y en línea).

---

# PARTE II — Preparación de entrevistas

## 3. El proceso y qué evalúa cada ronda

Los procesos varían, pero casi todas las empresas tecnológicas combinan:

| Ronda | Qué se evalúa | Cómo prepararla |
|---|---|---|
| **Filtro de reclutamiento** | Encaje, motivación, expectativas de compensación, disponibilidad | Historia de 60 s sobre ti; por qué esa empresa; **no des cifras antes de tiempo** sin pensarlo (sección 7) |
| **Coding (1–2 rondas, 45–60 min)** | Resolver un problema nuevo: aclarar, razonar, codificar, probar | Secciones 4–5 y Lab 6 |
| **System Design (1–2 rondas)** | Diseñar un sistema ambiguo con compromisos (a partir de mid/senior) | Fase 5 módulo 4 + sección 6 |
| **Conductual / liderazgo** | Cómo trabajas con otras personas, ante conflictos y fracasos | Método STAR, sección 6 |
| **Especialidad / profundidad** | Tu ruta (módulo 2): concurrencia, ML, seguridad, UI… | Proyecto de ruta y papers |
| **Comité de contratación** | Calibrar a partir de las notas de cada entrevistador | Tu **consistencia**: evita rondas desastrosas por no pedir aclaraciones |

**Qué evalúan de verdad** (formulado como lo hacen los entrevistadores): ¿**resolvió** el problema? ¿**comunicó** su razonamiento? ¿escribió **código limpio y correcto**? ¿**probó** su solución? ¿maneja los **casos límite**? ¿recibió **pistas** bien y las usó? ¿Sería **agradable trabajar** con esta persona? La mayoría de los rechazos no son «no supo el truco», sino **no comunicar, no probar o rendirse bajo presión**.

---

## 4. Live coding: el método de los 8 pasos (45 minutos)

| # | Paso | Minutos | Qué dices / haces |
|---|---|---|---|
| 1 | **Aclarar** | 3–5 | Entrada, salida, tamaño (`n`), ¿vacío? ¿negativos? ¿duplicados? ¿ordenado? ¿en memoria? ¿qué devolver si no hay solución? |
| 2 | **Ejemplos** | 2–3 | Uno normal y uno **límite**; dilos y verifica con el entrevistador |
| 3 | **Fuerza bruta** | 2–3 | «Lo más simple es X, `O(...)`»: demuestra que lo entendiste y te da una base correcta |
| 4 | **Optimizar** | 5–8 | Busca el **cuello de botella** (¿repito trabajo? ¿busco en una lista? ¿ordeno?), nombra el **patrón** (sección 5) y su complejidad objetivo |
| 5 | **Acordar** | 1 | «¿Te parece bien si implemento esta?» (evita escribir lo equivocado 20 minutos) |
| 6 | **Codificar** | 15–20 | Código **limpio**: nombres claros, funciones pequeñas, narra lo que haces; si te atascas, dilo y vuelve al ejemplo |
| 7 | **Probar** | 5 | **Ejecuta a mano** tu ejemplo y los límites (vacío, uno, duplicados, máximos); busca *off-by-one* |
| 8 | **Complejidad y mejoras** | 2 | Tiempo y espacio; «si `n` fuera 10⁹, haría…» |

**Reglas de oro:**
- **Piensa en voz alta**, siempre. El silencio no se puede evaluar.
- **Pide pistas pronto** si llevas 5 minutos sin avanzar; recibirlas bien es una señal positiva.
- **Una solución correcta y simple vale más que una óptima a medias.** Si no ves la óptima, entrega la de fuerza bruta funcionando y luego mejórala.
- **Prueba antes de que te lo pidan.** Un *bug* encontrado por ti es un punto a tu favor; encontrado por el entrevistador, no.
- Conoce **cómo se escribe** el lenguaje que uses (bibliotecas estándar: `collections`, `heapq`, `bisect`, `itertools`): no pierdas tiempo con la sintaxis.

### 4.1 Complejidad de un vistazo (qué esperar según `n`)
| `n` máximo | Complejidad aceptable | Típico |
|---|---|---|
| ≤ 10–12 | `O(n!)`, `O(2ⁿ·n)` | Backtracking, fuerza bruta |
| ≤ 20–25 | `O(2ⁿ)` | Subconjuntos, máscaras de bits |
| ≤ 500 | `O(n³)` | Programación dinámica 3D, Floyd-Warshall |
| ≤ 5 000 | `O(n²)` | DP sobre pares |
| ≤ 10⁵–10⁶ | `O(n log n)` | Ordenar, heap, búsqueda binaria |
| ≤ 10⁷–10⁸ | `O(n)` | Una pasada, hash, dos punteros, ventana |
| mayor | `O(log n)` / `O(1)` | Búsqueda binaria, fórmulas |

---

## 5. Los patrones (con el laboratorio)

> Aprender **patrones** (no 500 soluciones memorizadas) es lo que escala: cada patrón convierte una familia de problemas en una plantilla. En el Lab 6 cada patrón se verifica contra una **versión de fuerza bruta** sobre miles de entradas aleatorias: **esa es la técnica que debes usar para probar tu propia solución**.

| # | Patrón | Señal en el enunciado | Idea | Funciones del Lab 6 | Complejidad |
|---|---|---|---|---|---|
| 1 | **Hash + una pasada** | «par/tripleta que suma…», «¿ya lo vi?», conteos | Guardar lo visto en un diccionario | `dos_suma`, `subarreglos_con_suma` | `O(n)` |
| 2 | **Dos punteros** | Arreglo **ordenado** o simetría, pares | Un puntero en cada extremo (o lento/rápido) | `tres_suma`, `agua_atrapada` | `O(n)`–`O(n²)` |
| 3 | **Ventana deslizante** | Subcadena/subarreglo **contiguo** óptimo | Expandir a la derecha, **contraer** a la izquierda mientras se cumpla/viole | `subcadena_sin_repetidos`, `ventana_minima` | `O(n)` |
| 4 | **Cola/pila monótona** | «siguiente mayor», «máximo de cada ventana» | Mantener candidatos en orden y descartar los dominados | `siguiente_mayor`, `maximos_de_ventana` | `O(n)` |
| 5 | **Intervalos** | Reuniones, solapes, fusionar | **Ordenar por inicio**; barrer con un heap de finales | `fusionar_intervalos`, `salas_necesarias` | `O(n log n)` |
| 6 | **Búsqueda binaria** | Ordenado/rotado **o** «mínimo X tal que se pueda…» | Si «¿se puede con X?» es **monótono**, busca X | `buscar_en_rotado`, `capacidad_minima_envio` | `O(log n)` |
| 7 | **Heap / top-k** | «los k mejores», «mediana de un flujo» | Heap acotado de tamaño `k`; dos heaps para la mediana | `k_mas_cercanos`, `MedianaMovil` | `O(n log k)` |
| 8 | **Grafos: BFS/DFS, componentes** | Cuadrículas, redes, dependencias | BFS por capas; **Union-Find** para componentes dinámicos | `numero_de_islas`, `UnionFind` | `O(V+E)` |
| 9 | **Orden topológico** | Prerrequisitos, dependencias, ciclos | Kahn (grados de entrada) o DFS | `orden_de_cursos` | `O(V+E)` |
| 10 | **Caminos mínimos** | Rutas con costos | **Dijkstra** (pesos ≥ 0, heap) | `camino_mas_corto` | `O((V+E) log V)` |
| 11 | **Backtracking** | «Todas las combinaciones/permutaciones válidas» | Elegir → explorar → deshacer; **podar** | `permutaciones`, `subconjuntos_con_suma`, `parentesis_generados` | exponencial |
| 12 | **Programación dinámica** | «número mínimo/máximo/cuántas maneras», subproblemas que se repiten | Definir **estado**, **transición** y **caso base**; tabla o memoización | `monedas_minimas`, `distancia_edicion`, `subsecuencia_creciente_mas_larga`, `robo_de_casas` | `O(estados × transición)` |
| 13 | **Estructuras personalizadas** | «Diseña un…» | Combinar hash + lista/heap/árbol | `LRU`, `Trie`, `MedianaMovil` | `O(1)`/`O(L)` |
| 14 | **Bits y matemáticas** | Paridad, potencias de 2, módulos | Operaciones de bits, aritmética modular | (ejercicio) | `O(1)`–`O(log n)` |

### 5.1 Tres patrones en código, con su prueba contra fuerza bruta
```python
import random
from collections import deque

# --- Ventana deslizante: subcadena mas larga sin repetidos. O(n) frente a O(n^3) de la fuerza bruta.
def mejor_ventana(s):
    ultimo, ini, mejor = {}, 0, 0
    for i, c in enumerate(s):
        if c in ultimo and ultimo[c] >= ini:
            ini = ultimo[c] + 1                     # SALTA el inicio justo despues de la repeticion
        ultimo[c] = i
        mejor = max(mejor, i - ini + 1)
    return mejor

def bruta(s):
    return max((j - i for i in range(len(s)) for j in range(i, len(s) + 1) if len(set(s[i:j])) == j - i), default=0)

rnd = random.Random(1)
for _ in range(500):                               # LA TECNICA: probar lo rapido contra lo obvio con entradas aleatorias
    s = "".join(rnd.choice("abc") for _ in range(rnd.randint(0, 12)))
    assert mejor_ventana(s) == bruta(s), s
assert mejor_ventana("abba") == 2 and mejor_ventana("tmmzuxt") == 5     # los casos que rompen implementaciones ingenuas

# --- Pila monotona: siguiente elemento mayor. Cada indice entra y sale UNA vez: O(n) aunque haya un while anidado.
def siguiente_mayor(a):
    res, pila = [-1] * len(a), []
    for i, x in enumerate(a):
        while pila and a[pila[-1]] < x:
            res[pila.pop()] = x
        pila.append(i)
    return res
assert siguiente_mayor([2, 1, 2, 4, 3]) == [4, 2, 4, -1, -1]
for _ in range(300):
    a = [rnd.randint(0, 6) for _ in range(rnd.randint(0, 10))]
    assert siguiente_mayor(a) == [next((y for y in a[i + 1:] if y > a[i]), -1) for i in range(len(a))]

# --- Busqueda binaria SOBRE LA RESPUESTA: capacidad minima de un barco para enviar paquetes EN ORDEN en D dias.
def capacidad(pesos, dias):
    def cabe(cap):
        usados, carga = 1, 0
        for p in pesos:
            if carga + p > cap:
                usados, carga = usados + 1, 0
            carga += p
        return usados <= dias
    lo, hi = max(pesos), sum(pesos)                # la respuesta esta en [max, suma]; "cabe" es MONOTONA en cap
    while lo < hi:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if cabe(m) else (m + 1, hi)
    return lo
assert capacidad([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15 and capacidad([5], 1) == 5
```

### 5.2 Programación dinámica: un procedimiento de cuatro pasos
1. **Estado**: ¿qué información mínima describe un subproblema? (p. ej. `dp[i][j]` = distancia de edición entre los primeros `i` caracteres de `a` y los primeros `j` de `b`).
2. **Transición**: ¿cómo se construye el estado desde estados más pequeños? (insertar, borrar o sustituir → `min` de tres vecinos `+ 1`).
3. **Casos base**: `dp[0][j] = j`, `dp[i][0] = i`.
4. **Orden y respuesta**: ¿en qué orden se rellenan? ¿dónde está la respuesta? Después, **reduce la memoria** (solo dos filas: `O(|b|)`).

Señales de DP: «cuántas maneras», «mínimo/máximo», **subestructura óptima** y **subproblemas solapados** (la recursión ingenua repite trabajo; la memoización/tabla lo elimina). **Primero escribe la recursión, luego memoiza, luego conviértela en tabla.**

```python
from functools import lru_cache

def distancia(a, b):
    prev = list(range(len(b) + 1))                       # fila i = 0
    for i, ca in enumerate(a, 1):
        act = [i]
        for j, cb in enumerate(b, 1):
            act.append(min(prev[j] + 1, act[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = act
    return prev[-1]

@lru_cache(None)
def rec(a, b):                                           # la recursion "obvia", exponencial sin memoizar
    if not a or not b: return len(a) + len(b)
    if a[-1] == b[-1]: return rec(a[:-1], b[:-1])
    return 1 + min(rec(a[:-1], b), rec(a, b[:-1]), rec(a[:-1], b[:-1]))

for a, b, d in [("kitten", "sitting", 3), ("intention", "execution", 5), ("", "abc", 3), ("ab", "ba", 2)]:
    assert distancia(a, b) == rec(a, b) == d
assert distancia("abc", "yabd") == distancia("yabd", "abc")        # simetria: una propiedad que sirve de prueba
```

### 5.3 Plan de práctica de 12 semanas (≈ 5 h/semana)
| Semanas | Objetivo | Cómo |
|---|---|---|
| 1–2 | **Patrones 1–4** | 4 problemas por patrón (los del Lab 6 primero) |
| 3–4 | Patrones 5–7 y búsqueda binaria | Reescribe cada solución **sin mirar** a los 3 días |
| 5–6 | Grafos y árboles (8–10) | Dibuja el grafo antes de codificar |
| 7–8 | Backtracking y **DP** (11–12) | Recursión → memo → tabla, siempre en ese orden |
| 9 | Diseño de estructuras (13) y repaso | LRU, Trie, iterador, caché con TTL |
| 10–12 | **Simulacros** con tiempo y voz (2 por semana) | Pramp/Interviewing.io; **graba** uno y revísalo |

**Práctica deliberada, no maratón:** tras cada problema anota (1) **qué patrón** era y qué **señal** lo delataba, (2) **dónde te atascaste**, (3) el *bug* que tuviste. Revisa esa lista cada semana. Si no puedes resolver un problema en 30 minutos, **lee la solución, entiéndela, y reescríbela de memoria al día siguiente**: eso es aprender, no rendirse. **Cuenta de referencia:** unos 100–150 problemas bien trabajados (con repaso espaciado) rinden más que 500 resueltos una vez.

---

## 6. System design y entrevistas conductuales

### 6.1 System Design
Aplica el **método de seis pasos** del módulo 4 de la Fase 5 (requisitos → estimación → API/datos → arquitectura de alto nivel → profundización en 1–2 componentes → compromisos). En la entrevista:
- **Los primeros 5 minutos son requisitos**: funcionales (3–5 casos de uso) y **no funcionales** (escala, latencia, disponibilidad, consistencia). Nunca empieces dibujando cajas.
- **Estima** con números redondos y justifica (QPS, almacenamiento, ancho de banda); la **precisión no importa, el orden de magnitud sí**.
- **Elige 1–2 componentes para profundizar** (el entrevistador te guiará): ahí demuestras nivel. Para cada decisión, **di la alternativa descartada y por qué**.
- **Habla de fallos** (¿qué pasa si cae X?), de **cuellos de botella** y de **cómo medirías** si funciona (SLOs, métricas).
- Casos que debes poder resolver sin notas: **acortador de URLs, limitador de tasa, feed de noticias, chat, notificaciones, almacén de claves-valor, rastreador web, sistema de archivos tipo Drive, sugerencias de búsqueda (Trie)**. Para cada uno prepara un diagrama, la tabla de estimaciones y **dos puntos de profundización**.

### 6.2 Conductual: el método STAR
Las preguntas («cuéntame un conflicto con un compañero», «un proyecto que falló») evalúan **conducta pasada** como predictor. Estructura:
- **S**ituación (contexto en 1–2 frases) · **T**area (**tu** responsabilidad) · **A**cción (lo que **tú** hiciste y **por qué**: 60 % de la respuesta) · **R**esultado (**cuantificado** si es posible, y **qué aprendiste**).

**Prepara un «banco de historias»** de 6–8 episodios reales que puedas adaptar:
| Tema | Pregunta típica | Qué demuestra |
|---|---|---|
| Liderazgo sin autoridad | «Convenciste a otros de un cambio técnico» | Influencia, datos, escucha |
| Conflicto | «Desacuerdo fuerte con un colega o con tu jefe» | Empatía, objetividad, *disagree and commit* |
| Fracaso | «Un error que cometiste» | **Responsabilidad sin culpar**, aprendizaje, cambio de proceso |
| Ambigüedad | «Proyecto con requisitos poco claros» | Iniciativa, reducción de incertidumbre |
| Prioridades | «Demasiado trabajo y poco tiempo» | Criterio, comunicación, decir que no |
| Impacto | «Lo más difícil que has entregado» | Profundidad técnica y resultados medibles |
| Colaboración | «Ayudaste a crecer a alguien» | Mentoría |
| Incidente | «Una caída en producción» | Calma, método, postmortem sin culpa |

**Trampas comunes:** decir «nosotros» y nunca «yo» (el entrevistador evalúa **tu** aportación); historias sin resultado; **culpar a otros**; inventar (te preguntarán detalles: cada historia debe resistir tres «¿y por qué?»). Practica en voz alta con cronómetro: **2–3 minutos por historia**. Con la plantilla del [postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md) ya tienes la estructura de tu historia de «incidente».

**Preguntas que tú haces** al final (son parte de la evaluación): cómo es un buen primer año, cómo se decide qué construir, cómo manejan los incidentes, qué es lo más difícil del equipo, cómo es la revisión de código. Evita preguntar solo por beneficios.

---

## 7. Negociación (orientaciones generales, no asesoría)

> ⚖️ Esto es **orientación general** para quien empieza; las prácticas varían por país, empresa y nivel. Para decisiones con consecuencias importantes (contratos, equity, impuestos, cláusulas de no competencia), consulta a un profesional.

1. **La negociación empieza cuando hay una oferta, no antes.** Hasta entonces, tu objetivo es **superar las rondas** y mostrar interés. Cuando te pregunten por expectativas en el filtro, puedes responder con un **rango informado** (investiga el mercado: datos públicos y comparadores de salarios, y conversaciones con colegas) o devolver la pregunta («me gustaría conocer el rango del puesto»). **No te dejes presionar** a dar una cifra definitiva antes de conocer el puesto y el nivel.
2. **Mira el paquete completo** (*total compensation*): salario base, **bonus**, **equity** (acciones/opciones: calendario de consolidación o *vesting*, *cliff*, precio de ejercicio, qué pasa si te vas o hay una adquisición), **beneficios**, vacaciones, trabajo remoto, formación, **nivel** y **posibilidad de crecimiento**. El **nivel** del puesto determina el rango de futuras ofertas: a veces vale más negociar el nivel que el salario.
3. **Agradece, pide tiempo y por escrito.** «Me entusiasma la oferta. ¿Podría tener los detalles por escrito y unos días para revisarla?» Es una petición normal.
4. **Negocia con datos y un tono colaborativo**, no de confrontación: «Con base en mi experiencia en X y los rangos que he visto, esperaba algo cercano a Y. ¿Hay margen?». Una oferta competidora **real** es tu mejor argumento; **nunca inventes** una: se comprueba.
5. **Una contraoferta es un proceso, no un ultimátum.** Pregunta qué es flexible (base, bonus de firma, equity, nivel, fecha de inicio). Cuando aceptes, **acepta de verdad**: retractarte quema puentes.
6. **Conoce tu alternativa** (BATNA): ¿qué harás si dicen que no? Negocias con más calma si tienes otra opción (aunque sea quedarte donde estás).
7. **Después de aceptar:** lee el contrato (propiedad intelectual, cláusulas de exclusividad y no competencia, periodo de prueba, preaviso) y **guarda todo por escrito**.

---

## 8. Simulacros y hábitos

- **Pramp** (gratis, simulacros entre pares: tú entrevistas y te entrevistan) e **Interviewing.io** (con ingenieros de empresas grandes; algunos simulacros son anónimos) ⚠️ servicios externos: verifica su estado y condiciones actuales.
- **Graba** al menos un simulacro de coding y míralo: verás los silencios, las muletillas y los saltos sin explicar.
- **Entrena el entorno**: practica en el editor/pizarra que usarán (documento compartido, pizarra virtual, sin autocompletado). Prueba tu micrófono, cámara y conexión **antes**; ten agua; haz una pausa para pensar y dilo: «déjame pensar un minuto».
- **Gestiona el rechazo**: la tasa de aceptación en procesos competitivos es baja y **variable** (la calibración entre entrevistadores es ruidosa). Un «no» rara vez significa «no vales»; pide *feedback*, anota y repite. Trata los primeros procesos como **práctica remunerada con costo cero**.
- **Cuida la fase final**: la noche antes, descanso, no más problemas nuevos; repasa tus historias y tus plantillas.

---

## Errores típicos de este módulo
| Error | Consecuencia | Qué hacer |
|---|---|---|
| Empezar a codificar sin aclarar | Resuelves otro problema | Pasos 1–2 del método |
| Silencio mientras piensas | No hay nada que evaluar | Pensar en voz alta |
| Saltar directo a la solución «óptima» que memorizaste | Se nota; te fallan las variantes | Fuerza bruta primero, luego optimizar con razones |
| No probar el código | *Bugs* de índice que ve el entrevistador | Ejecutar a mano ejemplos y límites |
| Probar solo el ejemplo del enunciado | Casos límite fallan | Vacío, uno, duplicados, negativos, máximos |
| Memorizar 300 soluciones sin patrones | No transfiere a problemas nuevos | Aprender el patrón y la señal que lo delata |
| Leer papers sin escribir notas | Olvido en una semana | Media página con plantilla + explicar en voz alta |
| Tratar un paper como receta universal | Copiar arquitectura sin su contexto | Preguntar por supuestos y trade-offs |
| Historia STAR sin «yo» ni resultado | Respuesta vaga | Banco de historias con cifras |
| Dar una cifra salarial demasiado pronto | Pierdes margen | Rango informado o devolver la pregunta |
| Aceptar sin leer ni pedir por escrito | Sorpresas contractuales | Pedir la oferta por escrito y tiempo para revisarla |
| Practicar solo en silencio | No entrenas comunicar a la vez | Simulacros con otra persona |

## Ejercicios guiados
1. **Papers.** Lee Raft (pasadas 1 y 2) y escribe la plantilla de media página. Explícalo en 5 minutos a un amigo (o grábalo). ¿Qué parte tuviste que repetir?
2. **Reimplementa un paper.** Con el `map_reduce` del Lab 4, calcula un índice invertido y la frecuencia de palabras de un texto real (≥ 1 MB) con 1, 4 y 16 particiones. Comprueba que el resultado es idéntico y explica por qué reintentar una tarea *map* es seguro.
3. **TrueTime.** Modifica la simulación de la sección 2.4: ¿qué pasa si `eps` crece 10 veces? ¿Qué relación hay entre la espera media y `eps`? ¿Qué ocurriría si omitieras el *commit wait*? Construye un caso en que dos transacciones queden **mal ordenadas**.
4. **Atención.** Extiende la función `atencion` para varias cabezas con proyecciones aleatorias fijas y comprueba que la salida tiene la forma esperada; añade codificación posicional sinusoidal.
5. **Patrones con fuerza bruta.** Elige 5 funciones del Lab 6, escribe su versión de fuerza bruta **antes** de abrir la solución y compara en 1 000 entradas aleatorias. ¿Cuál tuvo el caso límite más sutil?
6. **Cronómetro.** Resuelve en 25 minutos, hablando en voz alta, `ventana_minima` y `orden_de_cursos`. Graba y anota los silencios de más de 20 segundos.
7. **Estado de la DP.** Para `monedas_minimas`, `distancia_edicion` y `robo_de_casas` escribe en papel estado, transición, casos base y orden de relleno **antes** de codificar.
8. **Banco STAR.** Escribe 6 historias con la plantilla (cada una ≤ 250 palabras, con una cifra y un aprendizaje). Pide a alguien que te haga tres «¿y por qué?» a cada una.
9. **System design.** Resuelve por escrito el «acortador de URLs» en 45 minutos y compáralo con la sección del módulo 4 de la Fase 5. Haz lo mismo con «limitador de tasa distribuido» usando lo del Lab 4 (ventana deslizante) de la Fase 5.
10. **Simulacro real.** Programa 3 simulacros (uno de coding, uno de system design, uno conductual) en Pramp o con compañeros; recoge *feedback* escrito y define **una** mejora para el siguiente.

## Preguntas de entrevista (sobre este módulo)
1. Resume en 5 minutos un paper de sistemas que hayas leído: problema, idea, trade-offs y qué usarías hoy.
2. En Dynamo, ¿por qué `R + W > N` no garantiza linealizabilidad? ¿Qué es un *sloppy quorum*?
3. ¿Por qué MapReduce necesita funciones deterministas y sin efectos laterales?
4. ¿Qué problema resuelve TrueTime y qué paga Spanner por ello?
5. ¿Por qué se divide por `√d_k` en la atención? ¿Cuál es su costo asintótico?
6. Explica el método con el que abordas un problema de coding nuevo.
7. ¿Cómo sabes que tu solución optimizada es correcta si no tienes casos de prueba?
8. ¿Cuándo usarías una ventana deslizante, una pila monótona o una búsqueda binaria sobre la respuesta?
9. Cuéntame de un error que cometiste y qué cambiaste después. (STAR)
10. ¿Cómo valorarías dos ofertas con salarios y equity distintos?
11. Diseña un acortador de URLs. ¿Qué cambia si cada enlace tiene analítica en tiempo real?
12. ¿Qué haces cuando te atascas durante una entrevista?

## Cierre del módulo
- [ ] Lab 6 en verde (parte A) y puedo nombrar el patrón y su señal para cada función.
- [ ] Tengo notas de ≥ 6 papers (incluidos Dynamo, MapReduce, Raft, Spanner y Attention) y puedo explicar cada uno en 5 minutos.
- [ ] Hice ≥ 6 simulacros con otra persona (al menos 2 de coding, 2 de system design, 2 conductuales) y tengo *feedback* escrito.
- [ ] Mi banco de 6–8 historias STAR está escrito, con cifras y aprendizajes.
- [ ] He investigado rangos de mercado para mi perfil y sé qué componentes del paquete me importan.

⬅️ [Módulo 2 — Rutas de especialización](modulo_02.md) · ➡️ [Módulo 4 — Capstone, Open Source y carrera](modulo_04.md)
