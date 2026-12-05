# Módulo 2 — Estructuras de datos: lineales, hash, árboles, heaps y tries

**Semanas 4–7 · Referentes:** Princeton Algorithms I & II (Sedgewick & Wayne), MIT 6.006, CS161, VisuAlgo, *Grokking Algorithms*.
**Laboratorios asociados:** `lab02_lineales.py`, `lab03_arboles.py`

## 1. Principio rector
Una estructura de datos es un **contrato** (operaciones y sus costos) más una **representación**. Elegirla bien es la optimización más rentable que existe: el mismo problema pasa de O(n²) a O(n) cambiando solo `list` por `set`.

## 2. Mapa de decisión
```
¿Necesito…                               →  Estructura
────────────────────────────────────────────────────────────────────────
acceso por posición                      →  array / list
insertar/borrar en los extremos          →  deque, lista enlazada
último en entrar, primero en salir       →  pila
primero en entrar, primero en salir      →  cola
buscar por clave en O(1) promedio        →  hash table (dict/set)
datos ordenados + buscar/insertar        →  árbol balanceado (AVL/RB), sorted container
el mínimo/máximo repetidamente           →  heap (cola de prioridad)
búsqueda por prefijo                     →  trie
agrupar elementos "conectados"           →  Union-Find
```

## 3. Arrays dinámicos
Un bloque contiguo con **capacidad** ≥ tamaño. Al llenarse, reserva el doble y copia (amortizado O(1), ver módulo 1).
```
tamaño=3  capacidad=4   [a][b][c][ ]
append(d) → [a][b][c][d]                  O(1)
append(e) → nueva capacidad 8, copia 4    O(n) puntual → O(1) amortizado
```
| Operación | Costo |
|---|---|
| `xs[i]` | O(1) |
| `append` / `pop()` | O(1) amortizado |
| `insert(i, x)` / `pop(i)` | O(n) (desplaza elementos) |
| `x in xs` | O(n) |
La **localidad de caché** (elementos contiguos) hace a los arrays mucho más rápidos que las listas enlazadas en la práctica.

## 4. Listas enlazadas
```
cabeza ──► [3 | ●]──► [7 | ●]──► [9 | ∅]  ◄── cola
```
| Operación | Simplemente enlazada (con cola) |
|---|---|
| Insertar al inicio / final | O(1) / O(1) |
| Borrar tras un nodo conocido | O(1) |
| Buscar / borrar por valor | O(n) |
| Acceso por índice | O(n) |

**Inversión en sitio** (Lab 2):
```python
previo, actual = None, cabeza
while actual:
    actual.sig, previo, actual = previo, actual, actual.sig
cabeza = previo
```
```
antes:   ∅ ◄ prev   [1]→[2]→[3]
paso 1:  [1]→∅      prev=[1]  actual=[2]
paso 2:  [2]→[1]→∅  prev=[2]  actual=[3]
paso 3:  [3]→[2]→[1]→∅
```
**Técnicas de entrevista:** punteros lento/rápido (detectar ciclo de Floyd, nodo medio), nodo ficticio (*dummy head*) para simplificar casos borde, revertir sublistas.

## 5. Pilas, colas y deques
```
PILA (LIFO)          COLA (FIFO)             DEQUE
 push ↓  ↑ pop       encolar →[ | | | ]→ desencolar   ambos extremos O(1)
 ┌───┐
 │ 3 │ ← tope
 │ 2 │
 │ 1 │
 └───┘
```
- **Pila:** llamadas a funciones, deshacer/rehacer, balanceo de paréntesis, evaluación postfija, DFS iterativo.
- **Cola:** BFS, planificación, buffers productor/consumidor.
- **Cola con dos pilas** (Lab 2): entrada y salida; se trasvasa solo si la salida está vacía ⇒ O(1) amortizado.
- En Python usa `collections.deque` (`list.pop(0)` es O(n)).

### 5.1 Pila monótona
Mantén una pila con valores ordenados para resolver "siguiente mayor", "rectángulo máximo en histograma", "temperaturas": cada elemento entra y sale una sola vez ⇒ **O(n)** aunque haya un `while` dentro del `for`.
```python
def siguiente_mayor(xs):
    res, pila = [-1] * len(xs), []
    for i, x in enumerate(xs):
        while pila and xs[pila[-1]] < x:
            res[pila.pop()] = x
        pila.append(i)
    return res
```

## 6. Tablas hash
```
clave ──hash()──► entero ──mod m──► casilla
 "ana"   → 48271 → 48271 % 8 = 7

Encadenamiento (separate chaining):        Direccionamiento abierto (linear probing):
 0: ∅                                       0: [  ][  ][b ][c ][  ]...
 1: → (b,2) → (k,9)                         si choca, prueba la siguiente casilla
 7: → (ana,5)
```
| Concepto | Detalle |
|---|---|
| **Factor de carga** α = n/m | Mantenerlo < ~0.7 (open addressing) o < ~1 (chaining) y **redimensionar** (rehash) al superarlo |
| Costo promedio | O(1) buscar/insertar/borrar (con buen hash y α acotado) |
| Peor caso | O(n) si todo colisiona (ataques de *hash flooding*; Python usa SipHash aleatorizado) |
| Claves | Deben ser **inmutables/hashables** y `a == b ⇒ hash(a) == hash(b)` |
| Orden | `dict` mantiene orden de inserción (desde Python 3.7), `set` no |

Patrones: **frecuencias** (`Counter`), **dos sumas** (buscar el complemento), **agrupar anagramas** (clave = letras ordenadas), **memoización**, deduplicación.
```python
def dos_sumas(xs, objetivo):
    vistos = {}
    for j, x in enumerate(xs):
        if objetivo - x in vistos:
            return vistos[objetivo - x], j
        vistos.setdefault(x, j)
```

### 6.1 Caché LRU
Hash + lista doblemente enlazada (o `OrderedDict`): `get`/`put` O(1); expulsa el menos recientemente usado. Es el patrón detrás de cachés de navegador, de BD y de CDN.

### 6.2 Patrones de arrays que debes dominar
- **Dos punteros** (extremos o lento/rápido): par con suma objetivo en arreglo ordenado, quitar duplicados.
- **Ventana deslizante** (`ventana_maxima_suma`): mantener una suma al mover la ventana en O(1).
- **Sumas de prefijos:** `P[i] = xs[0]+…+xs[i-1]`; suma de rango en O(1).

## 7. Árboles

### 7.1 Vocabulario
```
          50  ← raíz            altura = longitud del camino más largo raíz→hoja
         /  \                   profundidad(n) = distancia de la raíz a n
       30    70                 hoja = nodo sin hijos
      /  \     \                árbol binario: ≤ 2 hijos
    20   40    80               árbol completo: todos los niveles llenos salvo el último
```
**Recorridos** de un árbol binario:
| Recorrido | Orden | Uso |
|---|---|---|
| Preorden | raíz, izq, der | copiar/serializar |
| **Inorden** | izq, raíz, der | en un BST da los valores **ordenados** |
| Postorden | izq, der, raíz | borrar, calcular alturas |
| Por niveles | BFS con cola | distancia mínima a la raíz |

### 7.2 Árbol binario de búsqueda (BST)
**Propiedad:** para cada nodo, **todo** el subárbol izquierdo < nodo < **todo** el subárbol derecho.
```python
def contiene(raiz, k):
    while raiz:
        if k == raiz.valor: return True
        raiz = raiz.izq if k < raiz.valor else raiz.der
    return False
```
Costos: O(h) para buscar/insertar/borrar, con h entre log n (equilibrado) y n (degenerado: insertar 1, 2, 3, …).
```
Insertar 1,2,3,4 en orden:     1
                                \
                                 2          ← degenera en lista enlazada: h = n
                                  \
                                   3
```
**Eliminar** (3 casos): hoja → quitar; un hijo → reemplazar por el hijo; dos hijos → copiar el **sucesor inorden** (mínimo del subárbol derecho) y borrarlo de allí.
**Trampa de validación** (Lab 3): comprobar solo `izq < nodo < der` de cada nodo **no basta**; hay que propagar cotas `(mínimo, máximo)`.

### 7.3 Árboles balanceados (AVL y Red-Black)
Garantizan **h = O(log n)** reequilibrando con **rotaciones** tras insertar/borrar.
```
Rotación simple a la derecha (caso izquierda-izquierda):

      z                  y
     / \                / \
    y   T4     →       x   z
   / \                / \ / \
  x   T3             T1 T2 T3 T4
 / \
T1  T2
```
| Árbol | Invariante | Altura máxima | Uso típico |
|---|---|---|---|
| **AVL** | |h(izq) − h(der)| ≤ 1 en cada nodo | ≈ 1.44 log n | lecturas intensivas |
| **Red-Black** | colores: raíz negra, rojo no tiene hijo rojo, mismo nº de negros por camino | ≤ 2 log n | `TreeMap` de Java, `std::map` de C++, kernel de Linux |
| **B-Tree** | nodos con muchos hijos (cientos) | log_b n | **índices de bases de datos y sistemas de archivos** (menos accesos a disco) |
Python estándar no trae árbol balanceado; en producción usa `sortedcontainers.SortedList` o estructuras de bases de datos. Aun así debes poder **explicar** las rotaciones en entrevista y su relación con los B-Tree (Fase 4).

## 8. Heaps y colas de prioridad
**Heap binario de mínimo:** árbol **completo** donde cada padre ≤ sus hijos; se guarda en un array.
```
índice:  0   1   2   3   4   5   6
valor:  [1] [3] [2] [7] [4] [5] [9]

           1(0)
         /      \
       3(1)     2(2)           hijos de i:  2i+1, 2i+2
      /   \    /   \           padre de i:  (i-1)//2
    7(3) 4(4) 5(5) 9(6)
```
| Operación | Costo | Cómo |
|---|---|---|
| `peek` | O(1) | `a[0]` |
| `push` | O(log n) | añadir al final y **subir** mientras sea menor que el padre |
| `pop` | O(log n) | mover el último a la raíz y **hundir** |
| `heapify` (construir) | **O(n)** | hundir desde `n//2−1` hasta 0 |
| `heapsort` | O(n log n) in-place | construir + extraer |

Aplicaciones: **top-k** (heap de tamaño k ⇒ O(n log k)), mediana en flujo (dos heaps), **Dijkstra**, *merge* de k listas ordenadas, planificadores. En Python: `heapq` (min-heap; para máximo, invierte el signo).

## 9. Tries (árboles de prefijos)
```
Palabras: cas, casa, caso, cosa, per, perro

 (raíz)
  ├─ c ─┬─ a ─ s* ─┬─ a* ─ s*       * = fin de palabra
  │     │          └─ o*
  │     └─ o ─ s ─ a*
  └─ p ─ e ─ r* ─ r ─ o*
```
- Insertar/buscar: **O(L)** con L = longitud de la palabra, independiente de cuántas palabras haya.
- **Autocompletado:** bajar al nodo del prefijo y recorrer en DFS (hijos ordenados ⇒ salida alfabética).
- Costo: memoria (un diccionario/arreglo por nodo). Mejoras: **radix tree / trie comprimido** (nodos con etiquetas de varios caracteres), DAWG, arreglos de 26 hijos si el alfabeto es pequeño.
- Aplicaciones: autocompletado, correctores ortográficos, enrutamiento IP (longest prefix match), filtros de palabras.

## 10. Union-Find (conjuntos disjuntos)
Mantiene una partición de elementos con dos operaciones: `find(x)` (¿en qué conjunto está?) y `union(a, b)` (fusionar).
```
 antes:  {0} {1} {2} {3}        union(0,1), union(2,3), union(1,3)
 después: padre = [0, 0, 0, 2]  (un único conjunto; raíz 0)
```
Dos optimizaciones: **compresión de caminos** (aplanar en `find`) y **unión por tamaño/rango** ⇒ O(α(n)) amortizado (casi constante). Aplicaciones: **Kruskal**, componentes conexas dinámicas, detectar ciclos en grafos no dirigidos, percolación.

## 11. Tabla comparativa final
| Estructura | Acceso | Buscar | Insertar | Borrar | Orden | Notas |
|---|---|---|---|---|---|---|
| Array | O(1) | O(n) | O(n) / O(1)* | O(n) | no | *al final, amortizado |
| Lista enlazada | O(n) | O(n) | O(1)** | O(1)** | no | **con puntero al nodo |
| Hash table | — | O(1)* | O(1)* | O(1)* | no | *promedio |
| BST (balanceado) | — | O(log n) | O(log n) | O(log n) | sí | rango, sucesor |
| Heap | — | O(n) | O(log n) | O(log n)† | parcial | †solo el mínimo |
| Trie | — | O(L) | O(L) | O(L) | alfabético | prefijos |
| Union-Find | — | O(α) | — | — | — | conectividad |

## 12. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `lista.pop(0)` o `insert(0, x)` en bucle | `collections.deque` |
| Validar un BST solo con hijos directos | Propagar cotas (min, max) |
| Claves mutables en un `dict` | Solo tipos hashables/inmutables (tuplas, str) |
| Olvidar actualizar la **cola** al borrar/invertir | Probar con casos de 0, 1 y 2 nodos |
| Recursión sobre un árbol degenerado de 10⁵ nodos | Versión iterativa con pila explícita |
| Heap para "buscar un elemento" | El heap solo da el mínimo; usa hash o árbol |
| Confiar en que un BST sin balancear será log n | Árbol balanceado o datos barajados |
| Implementar un hash casero débil | Usar el del lenguaje; entender las colisiones |

## 13. Ejercicios guiados
1. Dibuja a mano el BST resultante de insertar 8, 3, 10, 1, 6, 14, 4, 7, 13 y su recorrido inorden. Elimina el 3 y el 8.
2. Detecta un ciclo en una lista enlazada con dos punteros (Floyd) y calcula dónde empieza.
3. Implementa una tabla hash con encadenamiento y rehash al superar α = 0.75; compara su rendimiento con `dict`.
4. Implementa `mediana_en_flujo` con dos heaps.
5. Fusiona k listas ordenadas con un heap en O(N log k).
6. Dibuja el trie de {"to", "tea", "ted", "ten", "i", "in", "inn"}.
7. Usa Union-Find para contar islas dinámicamente al añadir celdas de tierra.

## 14. Preguntas de entrevista técnica
1. ¿Por qué `dict` es O(1) "en promedio" y cuándo no lo es? ¿Qué es el factor de carga?
2. Compara chaining vs. open addressing. ¿Qué pasa al borrar en open addressing?
3. Implementa una cola con dos pilas y explica el costo amortizado.
4. Valida si un árbol binario es un BST. ¿Qué trampa tiene la solución ingenua?
5. ¿Por qué se usan **B-Trees** y no BST binarios en las bases de datos?
6. ¿Cuál es la diferencia entre un heap y un BST? ¿Cuándo usar cada uno?
7. Encuentra los k elementos más frecuentes en O(n log k).
8. Diseña un LRU cache con `get`/`put` en O(1).
9. ¿Cómo implementarías autocompletado para 10 millones de palabras con poco uso de memoria?
10. ¿Qué es la compresión de caminos y por qué hace que Union-Find sea casi O(1)?

**Anterior:** [modulo_01.md](modulo_01.md) · **Siguiente:** [modulo_03.md](modulo_03.md)
