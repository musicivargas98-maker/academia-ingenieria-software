# Módulo 3 — Ordenamiento, búsqueda y paradigmas de diseño

**Semanas 8–11 · Referentes:** MIT 6.006 (sorting, DP), Stanford CS161 (divide y vencerás, greedy, DP), Princeton Algorithms (mergesort/quicksort), *The Algorithm Design Manual*, NeetCode 150.
**Laboratorios asociados:** `lab04_ordenamiento.py`, `lab05_paradigmas.py`

## 1. Cómo se piensa un algoritmo
Ante un problema nuevo, sigue siempre este protocolo (el que se espera en una entrevista de Google/Meta):
1. **Aclara**: entradas, salidas, tamaños, casos límite (vacío, duplicados, negativos).
2. **Ejemplo pequeño** dibujado a mano.
3. **Fuerza bruta** primero: ¿cuál es su complejidad? ¿Es suficiente?
4. **Identifica el patrón**: ¿ordenar ayuda? ¿hay subproblemas repetidos? ¿decisión local óptima? ¿es un grafo?
5. **Define invariante y caso base**, codifica, **prueba con los bordes**.
6. **Analiza** tiempo y espacio y menciona mejoras.

## 2. Ordenamiento

### 2.1 Panorama
| Algoritmo | Mejor | Promedio | Peor | Espacio | Estable | Cuándo |
|---|---|---|---|---|---|---|
| Inserción | n | n² | n² | 1 | sí | n pequeño o casi ordenado |
| Selección | n² | n² | n² | 1 | no | pocas escrituras |
| **MergeSort** | n log n | n log n | n log n | n | sí | listas enlazadas, estabilidad, memoria externa |
| **QuickSort** | n log n | n log n | n² | log n | no | arrays en RAM, rapidez práctica |
| HeapSort | n log n | n log n | n log n | 1 | no | garantía + O(1) memoria |
| Counting / Radix | n+k | n+k | n+k | n+k | sí | claves enteras acotadas |
| **Timsort** (Python/Java) | n | n log n | n log n | n | sí | híbrido: aprovecha tramos ya ordenados |

**Cota inferior:** cualquier ordenamiento **por comparación** necesita Ω(n log n) comparaciones (hay n! permutaciones y un árbol de decisión binario con n! hojas tiene altura ≥ log₂(n!) ≈ n log n). Counting sort la "rompe" porque **no compara**.

### 2.2 MergeSort (divide y vencerás)
```
[5 2 4 7 1 3 2 6]
   ├─ [5 2 4 7] ─┬─ [5 2] → [2 5]
   │             └─ [4 7] → [4 7]      → mezcla → [2 4 5 7]
   └─ [1 3 2 6] ─┬─ [1 3] → [1 3]
                 └─ [2 6] → [2 6]      → mezcla → [1 2 3 6]
                                       → mezcla final → [1 2 2 3 4 5 6 7]
```
```python
def merge_sort(xs):
    if len(xs) <= 1: return list(xs)
    m = len(xs) // 2
    izq, der = merge_sort(xs[:m]), merge_sort(xs[m:])
    out, i, j = [], 0, 0
    while i < len(izq) and j < len(der):
        if izq[i] <= der[j]:            # <=  ⇒ estable
            out.append(izq[i]); i += 1
        else:
            out.append(der[j]); j += 1
    return out + izq[i:] + der[j:]
```
**Corrección** (invariante de la mezcla): `out` contiene los menores elementos ya ordenados de `izq[:i]` y `der[:j]`. **Costo:** T(n) = 2T(n/2) + O(n) ⇒ Θ(n log n); memoria O(n).

### 2.3 QuickSort
```
pivote = 4:   [7 2 9 4 1 4 8]  →  [2 1] [4 4] [7 9 8]
                                   <     =     >      ← partición en 3 zonas (Dijkstra)
```
- **Pivote aleatorio** ⇒ el peor caso (entradas ya ordenadas con pivote fijo) es improbable: esperado O(n log n).
- **3 zonas** (`<`, `==`, `>`): con muchos duplicados la partición de 2 zonas degrada a O(n²).
- **Recursar sobre la parte pequeña** y iterar sobre la grande acota la pila a O(log n).
- Mejora práctica: mediana de tres, cambio a inserción para n < ~16.

### 2.4 Cuándo NO ordenar con comparaciones
**Counting sort** para enteros en [0, k]; **Radix sort** por dígitos (LSD) ⇒ O(d(n + b)). Aplicación: ordenar edades, notas, IPs, strings de longitud fija.

### 2.5 Ordenar en Python
```python
sorted(xs, key=lambda p: (p.edad, p.nombre), reverse=False)   # estable, Timsort
xs.sort()                                                      # en sitio
```
La **estabilidad** permite ordenar por varias claves en pasadas sucesivas (primero la menos significativa).

### 2.6 Problemas que aparecen "disfrazados"
- **Inversiones** (cuántos pares desordenados): MergeSort modificado ⇒ O(n log n).
- **k-ésimo elemento**: Quickselect (promedio O(n)) o heap de tamaño k.
- **Intervalos solapados**: ordenar por inicio y barrer.
- **Mayoría, duplicados, anagramas**: ordenar o hashear.

## 3. Búsqueda binaria
```
xs = [1 3 5 7 9 11]  buscar 7           lo=0, hi=6 (exclusivo)
medio=3 → xs[3]=7 ✓
buscar 6: lo,hi: [0,6)→ medio 3 (7>6) hi=3 → medio 1 (3<6) lo=2 → medio 2 (5<6) lo=3 → lo=hi → no está
```
**Plantilla universal — `lower_bound`** (primer índice con `xs[i] >= x`):
```python
def lower_bound(xs, x):
    lo, hi = 0, len(xs)           # invariante: la respuesta está en [lo, hi]
    while lo < hi:
        medio = (lo + hi) // 2    # (en C/Java: lo + (hi - lo) // 2 para evitar overflow)
        if xs[medio] < x: lo = medio + 1
        else:             hi = medio
    return lo
```
Variantes: `upper_bound` (primer `> x`), primera/última aparición, conteo de apariciones = `upper − lower`.

**Binary search sobre la respuesta:** si existe un predicado monótono `f(v)` (falso…falso verdadero…verdadero), busca el menor `v` que lo cumple. Ejemplos: raíz entera, "mínima velocidad para terminar a tiempo", "capacidad mínima del camión", dividir libros entre páginas. Costo: O(log(rango) · costo de f).

**Error clásico:** `while lo <= hi` con `hi = medio` ⇒ bucle infinito. Fija **un** estilo de intervalo ([lo, hi) o [lo, hi]) y respétalo.

## 4. Divide y vencerás
Descomponer en subproblemas independientes del mismo tipo, resolverlos y **combinar**: MergeSort, QuickSort, búsqueda binaria, exponenciación rápida (`x^n = (x^(n/2))²`), Karatsuba, **par de puntos más cercano**. Complejidad con el Teorema Maestro (módulo 1). Diferencia con DP: en D&C los subproblemas **no se solapan**.

## 5. Backtracking (búsqueda exhaustiva con poda)
Construye la solución paso a paso; si un prefijo no puede llevar a una solución, **retrocede**.
```
elegir ─► explorar ─► deshacer
```
```python
def subconjuntos(xs):
    res, actual = [], []
    def bt(i):
        if i == len(xs):
            res.append(actual[:]); return
        bt(i + 1)                         # sin xs[i]
        actual.append(xs[i]); bt(i + 1)   # con xs[i]
        actual.pop()                      # DESHACER
    bt(0)
    return res
```
**Árbol de decisiones** (N reinas, n=4, fila por fila):
```
fila 0: col 0 ─┬─ fila 1: col 2 ── fila 2: ✗ (sin columnas libres) → retroceder
               └─ fila 1: col 3 ─ fila 2: col 1 ─ fila 3: ✗ → retroceder
        col 1 ─ fila 1: col 3 ─ fila 2: col 0 ─ fila 3: col 2 ✓ solución
```
**Poda:** descartar ramas imposibles lo antes posible (columnas y diagonales ocupadas; suma restante insuficiente). La poda convierte 2ⁿ en algo manejable.
Problemas típicos: N reinas, sudoku, permutaciones, combinaciones, subset-sum, generar paréntesis, word search, colorear grafos.
**Plantilla:** `def bt(estado): if es_solucion: guardar; for opcion in opciones_validas: aplicar; bt(...); deshacer`.

## 6. Algoritmos voraces (greedy)
Toman en cada paso la **mejor decisión local** esperando un óptimo global. Funcionan solo si se cumplen:
- **Propiedad de elección voraz:** existe una solución óptima que incluye la elección local.
- **Subestructura óptima.**
Se demuestran con **argumento de intercambio**: toma una solución óptima cualquiera y transfórmala para que use la elección voraz sin empeorarla.

**Selección de actividades:** ordena por **fin** y toma cada actividad compatible.
```
[(1,3),(2,4),(3,5),(0,6),(5,7),(8,9),(5,9)]   ordenadas por fin: (1,3),(2,4),(3,5),(0,6),(5,7),(8,9),(5,9)
toma (1,3) · salta (2,4) · toma (3,5) · salta (0,6) · toma (5,7) · toma (8,9) → 4 actividades
```
Otros greedy correctos: **Huffman**, **Kruskal**, **Prim**, **Dijkstra**, mochila fraccionaria, planificación por deadlines, "salto de saltos" (jump game).
**Greedy que falla:** monedas {1,3,4} para 6 (greedy: 4+1+1 = 3 monedas; óptimo 3+3 = 2) y **mochila 0/1** ⇒ necesitas DP.

## 7. Programación dinámica (DP)
**Cuándo:** hay **subestructura óptima** y **subproblemas solapados**. Es "recursión con memoria" o "llenar una tabla".

### 7.1 Receta en 6 pasos
1. **Estado:** ¿qué información identifica un subproblema? (`dp[i]`, `dp[i][j]`)
2. **Significado** exacto de `dp[...]` (en una frase).
3. **Recurrencia** (transición entre estados).
4. **Casos base.**
5. **Orden de cálculo** (de menor a mayor, dependencias resueltas).
6. **Respuesta** (qué celda) y **optimización de memoria** (¿solo necesito la fila anterior?).

### 7.2 Top-down vs. bottom-up
```python
from functools import lru_cache
@lru_cache(maxsize=None)
def fib(n):                 # top-down: recursión + memoización
    return n if n < 2 else fib(n-1) + fib(n-2)

def fib_tab(n):             # bottom-up: tabulación, O(1) memoria
    a, b = 0, 1
    for _ in range(n): a, b = b, a + b
    return a
```
Top-down es más natural (solo calcula lo necesario); bottom-up evita el límite de recursión y suele ser más rápido.

### 7.3 Catálogo de patrones
| Patrón | Estado | Recurrencia | Costo |
|---|---|---|---|
| **Mochila 0/1** | `dp[c]` = mejor valor con capacidad c | `max(dp[c], dp[c−w]+v)` iterando c **hacia atrás** | O(nW) |
| **Monedas (mínimo)** | `dp[m]` = mín. monedas para m | `min(dp[m−c]) + 1` | O(m·k) |
| **Monedas (formas)** | `dp[m]` | recorrer monedas en el bucle **externo** (no cuenta permutaciones) | O(m·k) |
| **LCS** | `dp[i][j]` = LCS de a[:i], b[:j] | igual: `dp[i−1][j−1]+1`; si no: `max` de arriba e izquierda | O(nm) |
| **Distancia de edición** | `dp[i][j]` | `min(ins, del, sust)` | O(nm) |
| **LIS** | `dp[i]` = LIS que termina en i | `max(dp[j])+1` (O(n²)) o *patience sorting* O(n log n) | |
| **Caminos en grilla** | `dp[r][c]` | `dp[r−1][c] + dp[r][c−1]` | O(fc) |
| **Kadane** (subarreglo máximo) | `mejor_terminando_aqui` | `max(x, prev + x)` | O(n) |
| **Partición/Subset-sum** | `dp[s]` booleano | `dp[s] |= dp[s−x]` | O(nS) |
| **DP en intervalos / bitmask** | `dp[i][j]` / `dp[mask]` | multiplicación de matrices, TSP | exponencial acotado |

### 7.4 Ejemplo trabajado: distancia de edición
`dp[i][j]` = mínimo de operaciones para convertir `a[:i]` en `b[:j]`.
```
          ""  s  i  t  t  i  n  g
     ""    0  1  2  3  4  5  6  7
     k     1  1  2  3  4  5  6  7
     i     2  2  1  2  3  4  5  6
     t     3  3  2  1  2  3  4  5
     t     4  4  3  2  1  2  3  4
     e     5  5  4  3  2  2  3  4
     n     6  6  5  4  3  3  2  3   ← distancia("kitten","sitting") = 3
```
Recurrencia: si `a[i−1] == b[j−1]`: `dp[i][j] = dp[i−1][j−1]`; si no: `1 + min(dp[i−1][j] (borrar), dp[i][j−1] (insertar), dp[i−1][j−1] (sustituir))`.

### 7.5 Reconstruir la solución
Guarda de qué estado viene cada celda (o recorre la tabla hacia atrás) para obtener **la subsecuencia / el camino**, no solo su valor.

## 8. ¿Qué paradigma uso? (árbol de decisión)
```
¿Piden contar/maximizar/minimizar con decisiones repetidas y subproblemas que se repiten?  → DP
¿Hay una regla de elección local con demostración de intercambio?                          → Greedy
¿Piden TODAS las soluciones o hay restricciones fuertes para podar?                        → Backtracking
¿Se divide en mitades independientes y se combina?                                         → Divide y vencerás
¿Puedo ordenar/hashear y resolver en una pasada?                                           → Ordenamiento + two pointers / hash
¿Es un grafo (relaciones, rutas, dependencias)?                                            → Módulo 4
```

## 9. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Usar greedy "porque parece natural" | Busca un contraejemplo (monedas {1,3,4}); demuestra con intercambio |
| `sorted` dentro de un bucle | Ordena una vez fuera |
| DP sin definir qué significa `dp[i]` | Escribe el significado en una frase antes de la recurrencia |
| Mochila hacia delante (reutiliza objeto) | Capacidad en orden **decreciente** para 0/1 |
| Backtracking olvidando **deshacer** | `append` ⇒ `pop` simétricos; prueba con n = 3 |
| Búsqueda binaria con `lo <= hi` y `hi = medio` | Un solo estilo de intervalo (`[lo, hi)`) |
| Recursión de 10⁵ niveles en DP top-down | Bottom-up o `sys.setrecursionlimit` + hilo grande (último recurso) |
| QuickSort con pivote fijo y duplicados | Pivote aleatorio y 3 zonas |

## 10. Ejercicios guiados
1. Implementa merge sort y verifica con 1000 listas aleatorias contra `sorted` (propiedad: salida ordenada y permutación de la entrada).
2. Cuenta inversiones en `[8, 4, 2, 1]` a mano y con tu código.
3. Resuelve N reinas imprimiendo una solución y cuenta cuántas hay para n = 8.
4. Genera todas las permutaciones sin repetir con duplicados en la entrada ([1,1,2]).
5. Mochila 0/1 con reconstrucción de los objetos elegidos.
6. Kadane: subarreglo de suma máxima, devolviendo también sus índices.
7. "Capacidad mínima del barco" con binary search sobre la respuesta.
8. Subsecuencia palíndroma más larga (DP de intervalos) y su relación con LCS.

## 11. Preguntas de entrevista técnica
1. ¿Por qué ordenar por comparación necesita Ω(n log n)? ¿Cómo lo evita counting sort?
2. Compara merge sort y quicksort: estabilidad, memoria, caso peor, localidad de caché.
3. ¿Qué es un algoritmo estable y por qué importa al ordenar registros?
4. Encuentra el k-ésimo mayor en O(n) esperado. ¿Y con garantía de peor caso O(n)? (median of medians)
5. Dado un arreglo rotado ordenado, busca un elemento en O(log n).
6. ¿Qué diferencia hay entre memoización y tabulación? ¿Cuándo preferirías cada una?
7. Demuestra con un contraejemplo que greedy no resuelve el cambio de monedas general.
8. ¿Cómo reduces la memoria de LCS de O(nm) a O(min(n,m))? ¿Qué pierdes?
9. Explica la diferencia entre backtracking y fuerza bruta.
10. ¿Qué es la programación dinámica *pseudopolinomial*? (mochila: O(nW) no es polinómico en el tamaño de la entrada).

**Anterior:** [modulo_02.md](modulo_02.md) · **Siguiente:** [modulo_04.md](modulo_04.md)
