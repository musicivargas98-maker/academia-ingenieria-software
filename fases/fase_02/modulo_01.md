# Módulo 1 — Matemática discreta y análisis de algoritmos

**Semanas 1–3 · Referentes:** MIT 6.042J (lógica, inducción, conteo, grafos), Stanford CS161 (análisis asintótico), Princeton Algorithms (análisis empírico), notas de Oxford/Cambridge.
**Laboratorio asociado:** `ejercicios/fase_02/lab01_discretas.py`

## 1. Por qué importa
Un algoritmo sin demostración es una opinión. La matemática discreta te da el lenguaje para **especificar** (qué debe cumplirse), **demostrar** (por qué se cumple) y **contar** (cuánto cuesta). Todo lo demás de la fase se apoya aquí.

## 2. Lógica proposicional y de predicados

### 2.1 Conectivos y equivalencias
| Símbolo | Lectura | En Python |
|---|---|---|
| ¬p | no p | `not p` |
| p ∧ q | p y q | `p and q` |
| p ∨ q | p o q | `p or q` |
| p → q | si p entonces q | `(not p) or q` |
| p ↔ q | p si y solo si q | `p == q` |

Equivalencias que debes saber de memoria:
```
De Morgan:          ¬(p ∧ q) ≡ ¬p ∨ ¬q        ¬(p ∨ q) ≡ ¬p ∧ ¬q
Implicación:        p → q ≡ ¬p ∨ q
Contrapositiva:     p → q ≡ ¬q → ¬p           (NO equivale a la recíproca q → p)
Distributiva:       p ∧ (q ∨ r) ≡ (p ∧ q) ∨ (p ∧ r)
Negación de ∀/∃:    ¬∀x P(x) ≡ ∃x ¬P(x)       ¬∃x P(x) ≡ ∀x ¬P(x)
```
**Verificación mecánica** (Lab 1):
```python
from itertools import product
def es_tautologia(f, n):
    return all(f(*v) for v in product((False, True), repeat=n))
```
`n` variables ⇒ 2ⁿ filas: la tabla de verdad es un algoritmo O(2ⁿ) (¡y decidir satisfacibilidad es NP-completo!).

### 2.2 Cuantificadores en código
```python
all(x > 0 for x in xs)      # ∀x ∈ xs: x > 0
any(x == 0 for x in xs)     # ∃x ∈ xs: x == 0
```
Aplicación real: **precondiciones, postcondiciones e invariantes** (`assert`).

## 3. Demostraciones

### 3.1 Técnicas
| Técnica | Idea | Ejemplo |
|---|---|---|
| Directa | De las hipótesis a la tesis | La suma de dos pares es par |
| Contrapositiva | Probar ¬q → ¬p | Si n² es par, n es par |
| Contradicción | Suponer lo contrario y llegar a algo absurdo | √2 es irracional |
| **Inducción** | Caso base + paso inductivo | Σ i = n(n+1)/2 |
| Inducción fuerte | Paso con todos los casos anteriores | Todo n ≥ 2 es producto de primos |

### 3.2 Inducción paso a paso
**Afirmación:** P(n): 1 + 2 + … + n = n(n+1)/2 para todo n ≥ 1.
1. **Base:** n = 1 → 1 = 1·2/2 ✓.
2. **Hipótesis inductiva:** supón P(k) cierta.
3. **Paso:** 1 + … + k + (k+1) = k(k+1)/2 + (k+1) = (k+1)(k+2)/2 = P(k+1) ✓.

### 3.3 Inducción y corrección de programas (invariante de bucle)
```python
def suma(xs):
    s = 0
    for i, x in enumerate(xs):
        # INVARIANTE al inicio de cada iteración: s == sum(xs[:i])
        s += x
    # Al terminar: i == len(xs)  ⇒  s == sum(xs)
    return s
```
El invariante es la hipótesis inductiva del bucle: se cumple **antes** de la primera iteración (base), se **preserva** en cada iteración (paso) y, al salir, implica la postcondición. Aplícalo a búsqueda binaria, partición de QuickSort y Dijkstra.

**Trampa clásica de "demostración" falsa:** "todos los caballos son del mismo color" (el paso inductivo falla para n = 1 → 2: no hay solapamiento). Siempre verifica que el paso cubre **todos** los casos desde la base.

## 4. Conjuntos, relaciones y funciones
```
A ∪ B   unión            A ∩ B   intersección     A \ B   diferencia
|A ∪ B| = |A| + |B| − |A ∩ B|                   (inclusión-exclusión, 2 conjuntos)
P(A)    conjunto potencia: |P(A)| = 2^|A|        A × B   producto cartesiano: |A||B|
```
En Python: `set`, `|`, `&`, `-`, `itertools.product`. Funciones: **inyectiva** (no hay dos entradas con la misma salida), **sobreyectiva** (toda salida se alcanza), **biyectiva** (ambas; tiene inversa). Una función hash **no** puede ser inyectiva en general (principio del palomar): por eso existen colisiones.

**Relaciones:** reflexiva, simétrica, transitiva. Una relación de **equivalencia** (las tres) particiona un conjunto en clases ⇒ es exactamente lo que implementa **Union-Find**. Un **orden parcial** (reflexiva, antisimétrica, transitiva) ⇒ base del orden topológico.

## 5. Conteo (combinatoria)
| Situación | Fórmula | Ejemplo |
|---|---|---|
| Regla del producto | n₁ · n₂ · … | 3 camisas × 4 pantalones = 12 |
| Permutaciones de n | n! | 5 libros en un estante: 120 |
| Variaciones (orden importa) | n!/(n−k)! | podio de 3 entre 10: 720 |
| Combinaciones (orden no importa) | C(n,k) = n!/(k!(n−k)!) | elegir 5 de 52: 2 598 960 |
| Con repetición (estrellas y barras) | C(n+k−1, k) | repartir 10 caramelos en 3 niños: 66 |
| Inclusión-exclusión | |A∪B∪C| = Σ|A| − Σ|A∩B| + |A∩B∩C| | desórdenes |
| Catalan | C(2n,n)/(n+1) | paréntesis balanceados, árboles binarios |

**Triángulo de Pascal** ⇒ C(n,k) = C(n−1,k−1) + C(n−1,k):
```
        1
       1 1
      1 2 1
     1 3 3 1
    1 4 6 4 1
```
**Principio del palomar:** n+1 objetos en n cajas ⇒ alguna caja tiene ≥ 2. Úsalo para probar que toda hash table con más claves que casillas tendrá colisiones.

**Por qué importa el conteo:** *cuántas* soluciones hay determina si la fuerza bruta es viable. Subconjuntos de n elementos: 2ⁿ. Permutaciones: n! (con n = 20 ya son 2.4 × 10¹⁸). Esto motiva la **poda** (backtracking) y la **programación dinámica**.

## 6. Teoría de números para programadores
```python
def mcd(a, b):                 # Euclides: mcd(a, b) = mcd(b, a mod b)
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a
```
- **Terminación:** el segundo argumento decrece estrictamente (a mod b < b) ⇒ por "buen orden" el bucle acaba. **Costo:** O(log min(a,b)) (peor caso: Fibonacci consecutivos).
- **Bézout:** existen x, y con ax + by = mcd(a,b). El algoritmo extendido los calcula.
- **Inverso modular:** a·x ≡ 1 (mod m) existe ⇔ mcd(a,m) = 1. Base de RSA y de la división en aritmética modular.
- **Criba de Eratóstenes:** O(n log log n). **Primalidad:** probar divisores hasta √n es O(√n); Miller-Rabin es probabilístico y rápido.
- **Aritmética modular:** `(a + b) % m`, `(a * b) % m` son seguras por pasos; `pow(a, b, m)` hace exponenciación modular en O(log b).

## 7. Teoría de grafos: vocabulario inicial
```
Grafo G = (V, E)        dirigido / no dirigido · ponderado
grado de un vértice     nº de aristas incidentes (entrada/salida si es dirigido)
camino · ciclo · conexo · árbol (conexo y acíclico: |E| = |V| − 1)
Lema del apretón de manos:  Σ grados = 2|E|
```
Una **representación** u otra cambia el costo (se profundiza en el módulo 4):
| | Matriz de adyacencia | Lista de adyacencia |
|---|---|---|
| Espacio | O(V²) | O(V + E) |
| ¿Existe la arista (u,v)? | O(1) | O(grado(u)) |
| Recorrer vecinos de u | O(V) | O(grado(u)) |
| Ideal para | grafos densos | grafos dispersos (lo normal) |

## 8. Análisis de algoritmos

### 8.1 Notación asintótica
| Notación | Significado | Lectura informal |
|---|---|---|
| f = **O**(g) | f ≤ c·g para n grande | "a lo sumo como g" (cota superior) |
| f = **Ω**(g) | f ≥ c·g | "al menos como g" (cota inferior) |
| f = **Θ**(g) | ambas | "crece igual que g" (cota ajustada) |

Jerarquía (de mejor a peor): `O(1) < O(log n) < O(√n) < O(n) < O(n log n) < O(n²) < O(n³) < O(2ⁿ) < O(n!)`.

| n | log n | n log n | n² | 2ⁿ |
|---|---|---|---|---|
| 10 | 3 | 33 | 100 | 1 024 |
| 1 000 | 10 | 9 966 | 10⁶ | ~10³⁰¹ |
| 10⁶ | 20 | 2·10⁷ | 10¹² | impensable |

**Reglas prácticas:** ignora constantes y términos menores; bucles anidados se **multiplican**, secuenciales se **suman**; un bucle que divide el rango a la mitad es log n; ¡cuidado con el costo oculto de las operaciones (`xs.insert(0, x)` es O(n), `x in lista` es O(n), `s += c` en bucle sobre strings es O(n²))!

### 8.2 Casos: mejor, peor, promedio
Búsqueda lineal: mejor O(1), peor O(n), promedio O(n). QuickSort: mejor/promedio O(n log n), peor O(n²) (evitado con pivote aleatorio). Un *peor caso* es una garantía; el *promedio* exige una distribución de entradas.

### 8.3 Análisis amortizado
`list.append` en un array dinámico: casi siempre O(1); de vez en cuando redimensiona y copia O(n).
```
Capacidad:  1 → 2 → 4 → 8 → 16 ...   (se duplica)
Copias totales para n inserciones: 1 + 2 + 4 + ... + n/2 < n  ⇒  O(n) total ⇒ O(1) amortizado por inserción
```
Método del contable: cobra 3 "monedas" por inserción: 1 la paga, 2 quedan de ahorro para la próxima copia. **Amortizado ≠ promedio**: es una garantía sobre cualquier secuencia de operaciones.

### 8.4 Recurrencias y Teorema Maestro
Divide y vencerás: T(n) = a·T(n/b) + f(n) (a subproblemas de tamaño n/b y trabajo f(n) para combinar).
Sea c = log_b a:
| Caso | Condición | Resultado |
|---|---|---|
| 1 | f(n) = O(n^(c−ε)) | T(n) = Θ(n^c) |
| 2 | f(n) = Θ(n^c) | T(n) = Θ(n^c log n) |
| 3 | f(n) = Ω(n^(c+ε)) y regularidad | T(n) = Θ(f(n)) |

Ejemplos: MergeSort T = 2T(n/2) + n ⇒ c = 1 ⇒ caso 2 ⇒ Θ(n log n). Búsqueda binaria T = T(n/2) + 1 ⇒ Θ(log n). Karatsuba T = 3T(n/2) + n ⇒ Θ(n^1.585).
Árbol de recursión de MergeSort:
```
nivel 0:               n                     → n trabajo
nivel 1:        n/2         n/2              → n
nivel 2:     n/4  n/4    n/4  n/4            → n
...           (log n niveles, n por nivel)   ⇒ n log n
```

### 8.5 Medir: análisis empírico
```python
import timeit, random

def medir(f, tamanos, repeticiones=5):
    for n in tamanos:
        datos = [random.random() for _ in range(n)]
        t = min(timeit.repeat(lambda: f(datos), number=1, repeat=repeticiones))
        print(f"n={n:>8}  t={t*1000:9.3f} ms")

medir(sorted, [10**3, 10**4, 10**5, 10**6])
```
**Prueba de duplicación:** si al duplicar n el tiempo se multiplica por ≈ 2 ⇒ O(n); ≈ 4 ⇒ O(n²); ≈ 2.1 ⇒ O(n log n); ≈ 1 ⇒ O(1)/O(log n). Usa `min` de varias repeticiones (reduce ruido), datos realistas y calienta el intérprete. En Python además mide memoria con `tracemalloc` y perfila con `cProfile`.

## 9. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| "O(n) siempre es mejor que O(n log n)" | Las constantes y n real importan: mide con tus datos |
| `if x in lista` dentro de un bucle | Convierte a `set`/`dict`: O(n²) → O(n) |
| Confundir la contrapositiva con la recíproca | p→q ≡ ¬q→¬p; q→p es otra afirmación |
| Inducción sin comprobar que el paso cubre desde la base | Verifica el primer paso inductivo explícitamente |
| Calcular C(n,k) con n!/... y desbordar/ralentizar | Multiplicativa `r*(n-k+i)//i` en O(k) |
| Decir "es O(n²)" sin indicar el parámetro | Define n (¿longitud?, ¿nº de dígitos?, ¿valor?) |
| Optimizar prematuramente con micro-trucos | Primero el algoritmo, luego mide, luego micro-optimiza |

## 10. Ejercicios guiados (antes del Lab 1)
1. Demuestra por inducción: 1 + 3 + 5 + … + (2n−1) = n².
2. Verifica con código que `(p → q) ∧ (q → r) → (p → r)` es tautología.
3. ¿Cuántas contraseñas de 8 caracteres hay con 62 símbolos? ¿Y sin repetir símbolos? ¿Y cuántas manos de póker (5 de 52)?
4. Con el principio del palomar demuestra que entre 13 personas hay dos que cumplen años el mismo mes.
5. Determina la complejidad: (a) dos bucles `for` anidados donde el interno va de `i` a `n`; (b) `while n > 1: n //= 2`; (c) `for i in range(n): j = 1; while j < n: j *= 2` (¿cuánto vale en total?).
6. Resuelve T(n) = 4T(n/2) + n con el Teorema Maestro.
7. Mide empíricamente `sorted`, `list.insert(0, x)` repetido y `set.add` y confirma sus órdenes con la prueba de duplicación.

## 11. Preguntas de entrevista técnica
1. Explica O, Ω y Θ con un ejemplo cada una. ¿Es correcto decir "QuickSort es O(n²)"? ¿Y "Ω(n)"?
2. ¿Por qué `append` es O(1) amortizado? ¿Qué pasaría si el array creciera de 1 en 1?
3. ¿Qué es un invariante de bucle? Da el de la búsqueda binaria.
4. ¿Cuántos subconjuntos tiene un conjunto de n elementos y cómo los generarías?
5. Define función hash ideal y explica por qué las colisiones son inevitables.
6. Dados dos enteros muy grandes, ¿cómo calculas su mcd eficientemente? ¿Cuántas iteraciones, a lo sumo?
7. ¿Cuál es la diferencia entre complejidad amortizada y de caso promedio?
8. Resuelve T(n) = 2T(n/2) + n log n (pista: el Teorema Maestro básico no aplica; usa el árbol de recursión).

## 12. Autoevaluación (Feynman)
Explica con tus palabras y un ejemplo cotidiano: "por qué un algoritmo O(n log n) gana a uno O(n²) cuando n crece" y "para qué sirve una demostración por inducción en programación". Registra en el cuaderno tres invariantes de bucle de algoritmos que hayas escrito.

**Anterior:** [README_FASE.md](README_FASE.md) · **Siguiente:** [modulo_02.md](modulo_02.md)
