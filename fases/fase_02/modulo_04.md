# Módulo 4 — Grafos y proyectos de la fase

**Semanas 12–14 · Referentes:** MIT 6.006 (grafos, caminos mínimos), Stanford CS161, Princeton Algorithms II (Sedgewick & Wayne), *The Algorithm Design Manual* (catálogo de problemas de grafos), VisuAlgo.
**Laboratorio asociado:** `lab06_grafos.py` · **Proyecto 2** (planificador de rutas) y cierre del Proyecto 1.

## 1. Modelar con grafos
Un grafo es la abstracción de **cosas y relaciones**. Reconocer que un problema *es* un grafo suele ser el 80 % de la solución.
| Problema | Nodos | Aristas | Algoritmo |
|---|---|---|---|
| Ruta en un mapa | intersecciones | calles (peso = distancia/tiempo) | Dijkstra / A* |
| Compilar con dependencias | módulos | "A depende de B" | Orden topológico |
| Redes sociales | personas | amistad | BFS (grados de separación), componentes |
| Laberinto | celdas | pasos permitidos | BFS / A* |
| Conectar ciudades con mínimo cable | ciudades | tendidos posibles (peso = costo) | Kruskal / Prim |
| Juego de palabras (word ladder) | palabras | difieren en 1 letra | BFS |
| Planificar cursos | cursos | prerrequisitos | Topológico + detección de ciclos |
| Estados de un puzzle | configuraciones | movimientos | BFS / A* |

## 2. Representaciones
```
Grafo:  A──B        Lista de adyacencia (dict)         Matriz de adyacencia
        │  │        A: [B, C]                              A B C
        C──┘        B: [A, C]                          A [ 0 1 1 ]
                    C: [A, B]                          B [ 1 0 1 ]
                                                       C [ 1 1 0 ]
```
```python
grafo = {"A": ["B", "C"], "B": ["A", "C"], "C": ["A", "B"]}              # sin pesos
grafo_p = {"A": [("B", 4), ("C", 1)], "B": [("A", 4)], "C": [("A", 1)]}  # con pesos
```
| | Lista | Matriz |
|---|---|---|
| Espacio | O(V + E) | O(V²) |
| ¿arista (u,v)? | O(grado u) | O(1) |
| Vecinos de u | O(grado u) | O(V) |
| Elegir | grafos dispersos (casi siempre) | densos o V pequeño |
Tip: si los nodos son enteros 0..n−1 usa listas de listas; si son objetos/strings, `dict`; si el grafo es una cuadrícula, **no construyas** el grafo: genera los vecinos al vuelo.

## 3. Recorridos

### 3.1 BFS (búsqueda en anchura) — cola
```python
from collections import deque
def bfs(grafo, origen):
    dist = {origen: 0}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for v in grafo.get(u, []):
            if v not in dist:          # marcar al ENCOLAR evita duplicados
                dist[v] = dist[u] + 1
                cola.append(v)
    return dist
```
```
origen=A:     A            nivel 0
            /   \
           B     C         nivel 1
          / \     \
         D   E     F       nivel 2     (la cola procesa nivel por nivel)
```
- Da la **distancia mínima en aristas** en grafos sin pesos (o con pesos iguales).
- O(V + E). Aplicaciones: camino más corto en laberintos, grados de separación, niveles de un árbol, word ladder, BFS multi-origen (propagación simultánea: "naranjas podridas").

### 3.2 DFS (búsqueda en profundidad) — pila / recursión
```python
def dfs(grafo, origen):
    visitados, orden, pila = set(), [], [origen]
    while pila:
        u = pila.pop()
        if u in visitados: continue
        visitados.add(u); orden.append(u)
        for v in reversed(grafo.get(u, [])):
            if v not in visitados: pila.append(v)
    return orden
```
- O(V + E). Aplicaciones: componentes conexas, detección de ciclos, orden topológico, backtracking sobre grafos, puentes/puntos de articulación, componentes fuertemente conexas (Tarjan/Kosaraju).
- **Recursión vs. pila explícita:** Python limita la recursión (~1000). En grafos grandes usa la pila explícita (los tests del Lab 6 lo exigen).
- **Clasificación de aristas** (en DFS dirigido): árbol, retroceso (⇒ **ciclo**), avance, cruzada.

### 3.3 Cuándo usar cuál
| Necesito | Usa |
|---|---|
| Camino más corto sin pesos | **BFS** |
| Explorar todo / existencia de camino / ciclos / topológico | **DFS** |
| Poco uso de memoria en grafos muy anchos | DFS |
| Poco uso de memoria en grafos muy profundos | BFS (o DFS iterativo profundizante) |

## 4. Componentes, ciclos y orden topológico
- **Componentes conexas** (no dirigido): lanza BFS/DFS desde cada nodo no visitado; cada lanzamiento = una componente. O con **Union-Find** (útil cuando las aristas llegan en flujo).
- **Islas:** contar componentes de `'1'` en una cuadrícula (flood fill iterativo).
- **Orden topológico (Kahn):** válido solo en **DAG** (grafo dirigido acíclico).
```python
def orden_topologico(grafo):
    grado = {}
    for u, vs in grafo.items():
        grado.setdefault(u, 0)
        for v in vs: grado[v] = grado.get(v, 0) + 1
    cola = deque(u for u, g in grado.items() if g == 0)
    orden = []
    while cola:
        u = cola.popleft(); orden.append(u)
        for v in grafo.get(u, []):
            grado[v] -= 1
            if grado[v] == 0: cola.append(v)
    if len(orden) != len(grado): raise ValueError("ciclo")
    return orden
```
```
 Dependencias: ropa→zapatos, calcetines→zapatos, ropa→abrigo
 Un orden válido:  calcetines, ropa, zapatos, abrigo
```
Si quedan nodos sin procesar, hay un **ciclo** (así detectan *build systems* y gestores de paquetes las dependencias circulares).

## 5. Caminos mínimos en grafos ponderados

### 5.1 Dijkstra (pesos ≥ 0)
**Idea:** mantén la mejor distancia conocida a cada nodo; extrae siempre el nodo pendiente con menor distancia: esa distancia ya es **definitiva** (no hay pesos negativos que la mejoren).
```python
import heapq, math
def dijkstra(grafo, origen):
    dist = {origen: 0}
    heap, hecho, n = [(0, 0, origen)], set(), 1
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in hecho: continue          # entrada obsoleta (lazy deletion)
        hecho.add(u)
        for v, w in grafo.get(u, []):
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                heapq.heappush(heap, (nd, n, v)); n += 1
    return dist
```
```
      B --2-- D
     /1       \5
    A          E        dist: A=0, B=1, C=4, D=3, E=8 (A→B→D→E)
     \4       /1
      C --1--/
```
- Costo O((V + E) log V) con heap binario.
- **Reconstruir el camino:** guarda `previo[v] = u` al mejorar y sigue los punteros desde el destino.
- **Con pesos negativos Dijkstra falla** ⇒ **Bellman-Ford** O(VE) (también detecta ciclos negativos) o **Floyd-Warshall** O(V³) para todos los pares.
- Trampas en Python: el heap compara tuplas; si dos distancias empatan intentará comparar los nodos (que pueden no ser comparables) ⇒ añade un **contador de desempate**.

### 5.2 A* (búsqueda informada)
Dijkstra expande en todas direcciones; A* prioriza por **f(n) = g(n) + h(n)**, donde `g` es el costo real acumulado y `h` una **estimación** al destino.
```
 Dijkstra: círculo creciente alrededor del origen
 A*:       elipse dirigida hacia la meta  (expande muchos menos nodos)
```
| Propiedad de h | Garantía |
|---|---|
| **Admisible** (nunca sobreestima el costo real) | A* devuelve un camino **óptimo** |
| **Consistente** (h(u) ≤ w(u,v) + h(v)) | además nunca reabre nodos ya cerrados |
| h = 0 | A* = Dijkstra |
Heurísticas: **Manhattan** (cuadrícula 4 direcciones), **Chebyshev**/octil (8 direcciones), **Euclídea**, **Haversine** (distancia sobre la esfera para coordenadas GPS). Una heurística que sobreestima da caminos rápidos pero no óptimos (*weighted A**).

### 5.3 Resumen
| Algoritmo | Pesos | Resultado | Costo |
|---|---|---|---|
| BFS | sin pesos | camino mínimo en aristas | O(V + E) |
| Dijkstra | ≥ 0 | un origen a todos | O((V+E) log V) |
| A* | ≥ 0 + heurística | origen→destino | depende de h |
| Bellman-Ford | cualquiera | un origen a todos; detecta ciclos negativos | O(VE) |
| Floyd-Warshall | cualquiera | todos los pares | O(V³) |
| DAG + orden topológico | cualquiera | un origen, grafos acíclicos | O(V + E) |

## 6. Árboles de expansión mínima (MST)
Dado un grafo conexo, no dirigido y ponderado, un **MST** conecta todos los vértices con **peso total mínimo** y sin ciclos (|V| − 1 aristas).
**Propiedad del corte:** para cualquier corte del grafo, la arista más ligera que lo cruza pertenece a algún MST. Es lo que justifica que Kruskal y Prim sean correctos.

### 6.1 Kruskal (ordenar aristas + Union-Find)
```python
def kruskal(n, aristas):                 # aristas: (peso, u, v)
    padre = list(range(n))
    def find(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]; a = padre[a]
        return a
    total, elegidas = 0, []
    for w, u, v in sorted(aristas):
        ru, rv = find(u), find(v)
        if ru != rv:                      # no forma ciclo
            padre[ru] = rv; total += w; elegidas.append((w, u, v))
    return total, elegidas
```
Costo O(E log E). Ideal para grafos dispersos.
### 6.2 Prim (crecer desde un nodo con heap)
Costo O(E log V) con heap; mejor en grafos densos. Siempre expande con la arista más ligera que sale del árbol actual.
```
 Ejemplo:  (0-1:1) (0-2:3) (1-2:3) (1-3:6) (2-3:4) (2-4:2) (3-4:5)
 Kruskal ordena: 1, 2, 3, 3, 4, 5, 6 → toma 0-1, 2-4, 0-2, [1-2 ciclo ✗], 2-3 → total 10
```
Aplicaciones: diseño de redes (fibra, eléctrica), clustering jerárquico (cortar las aristas más pesadas del MST), aproximación del viajante.

## 7. Mapa de algoritmos de grafos
```
                       ¿Qué pregunto?
 ┌───────────────┬────────────────┬───────────────────┬──────────────────┐
 ¿Alcanzable?    Camino mínimo    ¿Orden/dependencias?  ¿Conectar todo barato?
 BFS/DFS         ├ sin pesos: BFS  Orden topológico      Kruskal / Prim
 Componentes     ├ pesos ≥0: Dijkstra / A*   ¿ciclo?  DFS/Kahn
 Union-Find      └ negativos: Bellman-Ford
```
Para entrevista, además: **puentes y puntos de articulación** (Tarjan), **componentes fuertemente conexas** (Kosaraju/Tarjan), **flujo máximo** (Ford-Fulkerson/Edmonds-Karp), **bipartito** (2-coloreo por BFS), **ciclo euleriano/hamiltoniano** (el segundo es NP-completo).

## 8. Proyecto 2 — Planificador de rutas óptimas (guía de implementación)
Especificación completa en [README_FASE.md](README_FASE.md#proyecto-2--planificador-de-rutas-óptimas-dijkstra-y-a).

### 8.1 Arquitectura propuesta
```
rutas/
├── rutas/grafo.py        # Grafo ponderado: add_edge, vecinos, validar
├── rutas/dijkstra.py     # dijkstra(grafo, origen, destino=None) -> (dist, previo, expandidos)
├── rutas/astar.py        # a_estrella(grafo, origen, destino, h) -> (dist, camino, expandidos)
├── rutas/heuristicas.py  # manhattan, euclidea, haversine
├── rutas/mapas.py        # carga CSV/JSON, generador de cuadrículas con obstáculos
├── rutas/visual.py       # ASCII o PNG de la ruta
├── bench/compare.py      # Dijkstra vs A*: nodos expandidos y tiempo
└── tests/
```
### 8.2 Hitos
1. **Grafo + Dijkstra** con tests contra Bellman-Ford sobre grafos aleatorios (lo viste en los tests del Lab 6).
2. **A\*** con contador de nodos expandidos; test: misma distancia que Dijkstra en 1000 mapas aleatorios.
3. **Benchmark** en mapas de 100×100, 500×500 y 1000×1000 con densidades de obstáculos 10/30/50 %.
4. **README** con gráfico de nodos expandidos y explicación de por qué la heurística es admisible.
5. (Avanzado) Datos reales de OpenStreetMap, bidireccional, ruta alternativa.

### 8.3 Checklist de calidad
- [ ] Todas las funciones validan entradas (nodo inexistente, peso negativo).
- [ ] Sin recursión profunda; funciona con 10⁶ aristas.
- [ ] Tests deterministas (semilla fija) y casos límite (origen = destino, sin camino).
- [ ] Medidas con `perf_counter` y `tracemalloc`, no a ojo.
- [ ] Código revisado con `plantillas_big_tech/CODE_REVIEW_CHECKLIST.md` antes del PR.

## 9. Cierre del Proyecto 1 (autocompletado)
Con heap (top-k) y Trie ya implementados (módulo 2), cierra con: benchmark p50/p95/p99, comparación con `bisect` sobre lista ordenada, tabla de memoria, README y tests. Documenta **qué estructura ganó y por qué**: esa conclusión razonada es lo que distingue un ejercicio de un proyecto de ingeniería.

## 10. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| BFS que marca visitado al **desencolar** | Marcar al **encolar** (si no, el mismo nodo entra muchas veces) |
| DFS recursivo en grafos de 10⁵ nodos | Pila explícita |
| Dijkstra con pesos negativos | Bellman-Ford; valida los pesos al construir |
| Comparar nodos en el heap (`TypeError`) | Tupla `(dist, contador, nodo)` |
| Olvidar nodos que solo aparecen como vecinos | `grafo.get(u, [])` y normalizar al construir |
| Matriz de adyacencia con 10⁵ nodos (10¹⁰ celdas) | Lista de adyacencia |
| Heurística de A* que sobreestima | Admisible, o acepta que el resultado ya no es óptimo |
| Tratar un grafo dirigido como no dirigido (o al revés) | Decidirlo y documentarlo; añade ambas aristas si es no dirigido |
| Imprimir el grafo para depurar con 10⁶ nodos | Probar con casos pequeños y propiedades (invariantes) |

## 11. Ejercicios guiados
1. Dibuja y ejecuta a mano Dijkstra sobre un grafo de 6 nodos; anota la tabla `dist/previo` en cada paso.
2. Implementa *word ladder* (BFS) con un diccionario pequeño.
3. Detecta ciclos en un grafo **no dirigido** (DFS con padre / Union-Find) y en uno **dirigido** (colores / Kahn).
4. Resuelve "naranjas podridas" con BFS multi-origen.
5. Implementa 2-coloreo para decidir si un grafo es bipartito.
6. Construye un MST con Kruskal y verifica el resultado con Prim.
7. Compara A* con Manhattan vs. con h = 0 (Dijkstra) y con una heurística inadmisible: ¿qué pasa con el costo del camino?
8. Plan de cursos: dado prerrequisitos, devuelve un orden válido o indica el ciclo.

## 12. Preguntas de entrevista técnica
1. ¿Cuándo usarías BFS en lugar de DFS y viceversa?
2. ¿Por qué falla Dijkstra con aristas negativas? ¿Qué algoritmo usarías?
3. Explica A*. ¿Qué es una heurística admisible y qué ocurre si no lo es?
4. Detecta un ciclo en un grafo dirigido. ¿Y en uno no dirigido?
5. ¿Qué complejidad tiene Dijkstra con heap binario? ¿Y con heap de Fibonacci?
6. Dado un conjunto de tareas con dependencias, ¿cómo decides un orden válido? ¿Cuántos órdenes puede haber?
7. Diferencia entre Kruskal y Prim. ¿Cuándo prefieres cada uno?
8. Clona un grafo (copia profunda con ciclos). ¿Por qué necesitas un diccionario viejo→nuevo?
9. Encuentra el número mínimo de pasos para convertir "hit" en "cog" cambiando una letra a la vez.
10. Diseña el algoritmo de "personas que quizá conozcas" en una red social de 10⁹ nodos (pista: BFS acotado a 2 saltos, y límites de grado).

## 13. Cierre de la fase
Con el Lab 6 en verde y los dos proyectos publicados, completa la **evaluación de cierre** de [README_FASE.md](README_FASE.md#8-evaluación-de-cierre-de-fase) y haz el Quiz de la Fase 2 en `index.html`. Siguiente: **Fase 3 — Arquitectura de computadores, Sistemas Operativos y Redes**.

**Anterior:** [modulo_03.md](modulo_03.md)
