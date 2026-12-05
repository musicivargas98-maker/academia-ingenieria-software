# Fase 2 — Matemáticas Discretas, Estructuras de Datos y Algoritmos

| | |
|---|---|
| **Duración** | 3–4 meses (≈ 14 semanas a 15–20 h/semana) |
| **Referentes** | MIT 6.042J · MIT 6.006 · Stanford CS161 · Princeton Algorithms I & II · notas de Oxford/Cambridge |
| **Lenguajes** | Python 3 (principal); opcional reimplementar piezas clave en C++, Java o Go |
| **Herramientas** | `unittest`/`pytest`, `timeit`, `cProfile`, `tracemalloc`, VisuAlgo |
| **Proyectos** | (1) Motor de autocompletado con Tries y métricas de latencia · (2) Planificador de rutas con Dijkstra y A* |
| **Laboratorios** | `ejercicios/fase_02/` (6 retos, 144 tests con comprobaciones de rendimiento) |
| **Prerrequisito** | Fase 1: funciones, recursión, POO básica, tests, Git |

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. Razonar con **lógica proposicional, inducción y combinatoria** y usarlas para justificar la corrección de un algoritmo.
2. Analizar el costo de un programa con **O, Ω, Θ**, análisis amortizado y recurrencias, y **medirlo** en la práctica.
3. Implementar desde cero y elegir con criterio: arrays dinámicos, listas enlazadas, pilas, colas, hash tables, BST/AVL/Red-Black, heaps, tries y Union-Find.
4. Dominar los paradigmas: **divide y vencerás, greedy, backtracking y programación dinámica**.
5. Modelar problemas como **grafos** y resolverlos con BFS, DFS, orden topológico, Dijkstra, A*, Prim y Kruskal.
6. Resolver problemas de entrevista por **patrones** (two pointers, sliding window, pilas monótonas, binary search on answer, DP 1D/2D…).
7. Escribir benchmarks honestos y perfilar tiempo y memoria.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo | Laboratorios |
|---|---|---|---|---|
| 1 | Matemática discreta y análisis de algoritmos | 1–3 | [modulo_01.md](modulo_01.md) | Lab 1 |
| 2 | Estructuras de datos: lineales, hash, árboles, heaps, tries | 4–7 | [modulo_02.md](modulo_02.md) | Labs 2 y 3 |
| 3 | Ordenamiento, búsqueda y paradigmas de diseño | 8–11 | [modulo_03.md](modulo_03.md) | Labs 4 y 5 |
| 4 | Grafos y proyectos de la fase | 12–14 | [modulo_04.md](modulo_04.md) | Lab 6 + proyectos |

## 3. Temas obligatorios
- **Discretas:** lógica proposicional y de predicados, demostración (directa, contradicción, **inducción**), conjuntos, relaciones, funciones, conteo (permutaciones, combinaciones, binomial, Catalan), principio de inclusión-exclusión, probabilidad discreta básica, teoría de números (mcd, aritmética modular), **teoría de grafos**.
- **Análisis:** O, Ω, Θ; mejor/peor/promedio; amortizado; recurrencias y **Teorema Maestro**.
- **Estructuras:** array dinámico, lista enlazada, pila, cola, deque, hash table (colisiones, factor de carga), BST, **AVL/Red-Black**, heap, trie, Union-Find.
- **Algoritmos:** MergeSort, QuickSort, búsqueda binaria (y sobre la respuesta), backtracking, greedy, programación dinámica, BFS/DFS, orden topológico, Dijkstra, A*, Prim, Kruskal.
- **Medición:** `timeit`, perfiles de CPU y memoria, curvas de crecimiento empíricas.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Demostrar por inducción la corrección de un bucle o de una recurrencia.
- [ ] Dado un código, deducir su complejidad en tiempo y espacio en menos de 2 minutos.
- [ ] Implementar de memoria: hash table con encadenamiento, BST con eliminación, heap, trie, Union-Find.
- [ ] Explicar cuándo usar cada estructura (tabla de trade-offs) sin consultar.
- [ ] Resolver un problema nuevo identificando su patrón y justificando greedy vs. DP.
- [ ] Escribir la recurrencia y la tabla de una DP 2D antes de codificar.
- [ ] Modelar un problema real como grafo y elegir el algoritmo correcto.
- [ ] Llegar a **100+ problemas** resueltos (NeetCode 150 como columna vertebral) con ≥ 70 % sin ayuda.
- [ ] Laboratorios `ejercicios/fase_02/` en verde (6/6).

## 5. Recursos de la fase
- 🎓 **MIT 6.042J** (lógica, inducción, conteo, grafos), **MIT 6.006**, **Stanford CS161**, **Princeton Algorithms I & II** (Sedgewick & Wayne; implementaciones muy claras), notas de matemática discreta/algoritmos de **Oxford y Cambridge**.
- 📖 *Grokking Algorithms* (introducción visual), *The Algorithm Design Manual* (Skiena; "war stories" y catálogo de problemas), *CLRS* (referencia, no lectura lineal).
- 🧩 **NeetCode 150**, **LeetCode**, **VisuAlgo** (animaciones), **Exercism**.
- Material de la Academia: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md).

## 6. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Lógica, demostraciones, conjuntos | Lab 1 (`es_tautologia`, `son_equivalentes`) |
| 2 | Inducción, conteo, Pascal, teoría de números | Lab 1 completo en verde |
| 3 | Big O, recurrencias, amortizado, benchmarking | Tabla de costos propia en el cuaderno + gráfico empírico |
| 4 | Arrays dinámicos, listas, pilas, colas | Lab 2 (primera mitad) |
| 5 | Hash tables, two pointers, sliding window | Lab 2 completo |
| 6 | BST, balanceo (AVL/Red-Black) | Lab 3 (BST) |
| 7 | Heaps, tries, Union-Find | Lab 3 completo + **inicio Proyecto 1** |
| 8 | MergeSort, QuickSort, búsqueda binaria | Lab 4 (primera mitad) |
| 9 | Quickselect, counting sort, divide y vencerás | Lab 4 completo |
| 10 | Backtracking y greedy | Lab 5 (primera mitad) + Proyecto 1 MVP |
| 11 | Programación dinámica | Lab 5 completo |
| 12 | Grafos: BFS/DFS, topológico, componentes | Lab 6 (primera mitad) |
| 13 | Dijkstra, A*, Prim, Kruskal | Lab 6 completo + Proyecto 2 MVP |
| 14 | Repaso, quiz ≥ 80 %, proyectos publicados | Cierre de fase |

**Ritmo de práctica:** desde la semana 4, 4–5 problemas de LeetCode/NeetCode por semana (1 fácil + 2 medios + 1 difícil opcional), siempre con tiempo limitado (30 min) y luego revisión de la solución óptima.

## 7. Proyectos reales de portafolio

### Proyecto 1 — Motor de autocompletado y búsqueda con Tries y métricas de latencia
**Problema:** sugerir palabras a medida que el usuario escribe, sobre un diccionario masivo, en pocos milisegundos.

**MVP (obligatorio)**
- `Trie` con `insertar`, `contiene`, `tiene_prefijo`, `autocompletar(prefijo, k)`.
- Carga de un diccionario real de ≥ 100 000 palabras (por ejemplo, listas de palabras públicas del español/inglés) desde archivo.
- **Ranking** de sugerencias por frecuencia de uso (archivo palabra→frecuencia) y desempate alfabético; top-*k* con heap.
- Módulo de **benchmark**: latencia p50/p95/p99 para 10 000 consultas con prefijos de longitud 1–6, memoria usada (`tracemalloc`), tiempo de construcción.
- Comparación con la línea base ingenua (lista ordenada + `bisect`, y escaneo lineal) con una tabla en el README.
- Tests (`unittest`/`pytest`) incluyendo comparación contra fuerza bruta y casos límite (Unicode, prefijo vacío).
- CLI interactiva (`python -m autocompletar "pre"`).

**Nivel avanzado**
- **Trie comprimido** (radix tree) o DAWG para reducir memoria; reporta el ahorro.
- Corrección ortográfica con **distancia de edición** acotada (búsqueda en el trie con poda).
- Actualización incremental de frecuencias (el usuario "enseña" al motor).
- Persistencia (serialización compacta) y carga en < 1 s.
- Gráficos de latencia vs. tamaño del diccionario (matplotlib) que verifiquen la complejidad O(L).

**Estructura sugerida**
```
autocompletar/
├── autocompletar/{__init__,trie,ranking,cli}.py
├── bench/{benchmark.py,resultados.md}
├── datos/ (diccionario y frecuencias, con su licencia)
├── tests/
└── README.md  (diseño, complejidad, tabla de benchmarks, limitaciones)
```
**Criterios de aceptación:** p95 < 5 ms para top-10 con 100 000 palabras; README con tabla comparativa y análisis; tests en verde.

### Proyecto 2 — Planificador de rutas óptimas (Dijkstra y A*)
**Problema:** hallar la ruta más corta/rápida entre dos puntos de una red de calles o de una grilla con obstáculos.

**MVP (obligatorio)**
- Grafo ponderado con lista de adyacencia (carga desde CSV/JSON o mapa sintético de cuadrícula).
- **Dijkstra** con heap y reconstrucción del camino.
- **A\*** con heurística admisible (Manhattan/Euclídea/Haversine según el mapa) y contador de **nodos expandidos**.
- Comparativa Dijkstra vs. A* (nodos expandidos y tiempo) en ≥ 5 mapas.
- Validación de entradas (nodos inexistentes, pesos negativos, grafo no conexo).
- Tests con casos conocidos y verificación cruzada contra una referencia (Bellman-Ford o BFS en grafos unitarios).
- Visualización básica (ASCII o imagen) de la ruta.

**Nivel avanzado**
- Importar un extracto real de calles (OpenStreetMap) y rutas por distancia o tiempo.
- Búsqueda **bidireccional** o ALT (landmarks).
- Restricciones: evitar peajes, tiempos por tipo de vía, rutas alternativas (*k* caminos más cortos).
- Benchmark con grafos de 10⁵–10⁶ aristas y perfil de memoria.
- API mínima (función `ruta(origen, destino, criterio)`) lista para usar en la Fase 4.

**Criterios de aceptación:** A* expande significativamente menos nodos que Dijkstra en mapas grandes con la misma longitud de ruta; documentación de por qué la heurística es admisible.

## 8. Evaluación de cierre de fase
1. 7 módulos marcados en `index.html`.
2. `python ejercicios/fase_02/verificar_fase_02.py` → **6/6 labs**.
3. Quiz Fase 2 con ≥ 80 %.
4. ≥ 100 problemas resueltos (registro en tu cuaderno con patrón y complejidad).
5. Ambos proyectos en GitHub con README, benchmarks y tests.
6. Un **postmortem personal** de un algoritmo que implementaste mal (plantilla `BLAMELESS_POSTMORTEM.md`, sección 11).

## 9. Errores típicos de la fase
- **Memorizar soluciones** de LeetCode sin entender el patrón: reconoces el problema, no lo resuelves cuando cambia.
- Optimizar sin **medir**: la constante y la memoria también importan.
- Ignorar casos límite: lista vacía, un elemento, duplicados, negativos, ciclos.
- Usar recursión en grafos/árboles profundos sin considerar el límite de pila.
- Confundir **tiempo amortizado** con **tiempo promedio** (el primero es garantía; el segundo depende de la distribución).
- Saltarse las demostraciones: la inducción es la herramienta para *saber* que tu algoritmo es correcto.
- Resolver problemas en el editor sin pensar antes en papel: dibuja el ejemplo, el invariante y el caso base.
