# Módulo 2 — Python sólido: abstracción, recursión y orden superior

**Semanas 3–5 · Referentes:** CS50x (Weeks 1–6), CS 61A (Lecturas 1–11), *Automate the Boring Stuff*.
**Laboratorios asociados:** `lab02_texto.py`, `lab03_recursion.py`, `lab04_orden_superior.py`

## 1. Abstracción y descomposición

**Abstracción** = ofrecer una interfaz simple que oculta detalles. Una función es una abstracción: quien la usa conoce *qué* hace (contrato), no *cómo*.

### 1.1 Contrato de una función
```python
def promedio(valores: list[float]) -> float:
    """Devuelve la media aritmética.

    Precondición: `valores` no vacía.
    Lanza ValueError si está vacía.
    """
    if not valores:
        raise ValueError("promedio() requiere al menos un valor")
    return sum(valores) / len(valores)
```
Buenas prácticas:
- Una función, una responsabilidad.
- Nombres con verbo (`calcular_total`, `es_primo`).
- Parámetros ≤ 4; si hay más, agrupa en un objeto.
- Preferir **funciones puras** (mismo input → mismo output, sin efectos secundarios): son fáciles de probar.
- Separar **lógica** de **entrada/salida**.

### 1.2 Descomposición top-down (ejemplo)
Problema: "contar las 3 palabras más frecuentes de un texto".
```
top_palabras(texto, n)
 ├── normalizar(texto)      → minúsculas, sin puntuación
 ├── tokenizar(texto)       → lista de palabras
 └── contar(palabras)       → dict palabra→frecuencia
```
```python
import re
from collections import Counter

def tokenizar(texto: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü]+", texto.lower())

def top_palabras(texto: str, n: int = 3) -> list[tuple[str, int]]:
    return Counter(tokenizar(texto)).most_common(n)

print(top_palabras("El gato y el perro. El gato duerme.", 2))
# [('el', 3), ('gato', 2)]
```

## 2. Estructuras nativas y su costo
| Estructura | Uso | Acceso | Búsqueda `in` | Insertar al final |
|---|---|---|---|---|
| `list` | secuencia mutable | O(1) | O(n) | O(1) amortizado |
| `tuple` | secuencia inmutable | O(1) | O(n) | — |
| `dict` | clave→valor | O(1) prom. | O(1) prom. | O(1) prom. |
| `set` | únicos | — | O(1) prom. | O(1) prom. |
| `deque` | cola doble | extremos O(1) | O(n) | O(1) |

```python
# ❌ O(n²): `in` sobre lista dentro de bucle
vistos = []
for x in datos:
    if x not in vistos:
        vistos.append(x)

# ✅ O(n): set
vistos = set()
for x in datos:
    vistos.add(x)
```
Comprensiones:
```python
cuadrados_pares = [x * x for x in range(20) if x % 2 == 0]
indice = {p.nombre: p for p in personas}
unicos = {w.lower() for w in palabras}
```

## 3. Recursión

### 3.1 Anatomía
Toda función recursiva tiene:
1. **Caso base**: se resuelve sin recursión.
2. **Paso recursivo**: reduce el problema hacia el caso base.
```python
def factorial(n: int) -> int:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    if n == 0:              # caso base
        return 1
    return n * factorial(n - 1)   # paso recursivo
```
Traza de `factorial(3)`:
```
factorial(3)
 └─ 3 * factorial(2)
         └─ 2 * factorial(1)
                 └─ 1 * factorial(0)
                         └─ 1
 resuelve: 1 → 1 → 2 → 6
```
**Pregunta guía:** "si supiera la solución al problema más pequeño, ¿cómo construyo la del actual?" (fe recursiva).

### 3.2 Recursión sobre estructuras
```python
def aplanar(lista):
    """Aplana listas anidadas arbitrariamente."""
    resultado = []
    for x in lista:
        if isinstance(x, list):
            resultado.extend(aplanar(x))
        else:
            resultado.append(x)
    return resultado

aplanar([1, [2, [3, 4]], 5])   # [1, 2, 3, 4, 5]
```
```python
def permutaciones(items):
    if len(items) <= 1:
        return [list(items)]
    out = []
    for i, x in enumerate(items):
        resto = items[:i] + items[i+1:]
        for p in permutaciones(resto):
            out.append([x] + p)
    return out
```

### 3.3 Fibonacci: el caso de estudio del costo
```python
def fib(n):                    # ❌ O(2^n)
    return n if n < 2 else fib(n-1) + fib(n-2)
```
Árbol de llamadas de `fib(5)`: `fib(3)` se calcula 2 veces, `fib(2)` 3 veces…
```
                fib(5)
              /        \
         fib(4)        fib(3)
        /     \        /    \
    fib(3)  fib(2)  fib(2) fib(1)
```
**Memoización** (guardar resultados):
```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):                    # ✅ O(n) tiempo, O(n) espacio
    return n if n < 2 else fib(n-1) + fib(n-2)

def fib_iter(n):               # ✅ O(n) tiempo, O(1) espacio
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```
Esto es el germen de la **programación dinámica** (Fase 2).

### 3.4 Recursión vs. iteración
| Recursión | Iteración |
|---|---|
| Natural en árboles, backtracking, divide y vencerás | Natural en secuencias lineales |
| Cada llamada consume stack (`RecursionError` ≈ 1000 niveles) | Espacio constante |
| Python **no** optimiza la recursión de cola | — |

## 4. Funciones de orden superior (HOF)
En Python las funciones son **objetos de primera clase**: se asignan, pasan y devuelven.
```python
def aplicar(f, xs):
    return [f(x) for x in xs]

aplicar(str.upper, ["a", "b"])        # ['A', 'B']

nums = [1, 2, 3, 4, 5, 6]
list(map(lambda x: x * 2, nums))              # [2,4,6,8,10,12]
list(filter(lambda x: x % 2 == 0, nums))      # [2,4,6]
from functools import reduce
reduce(lambda acc, x: acc + x, nums, 0)       # 21

sorted(personas, key=lambda p: (p.edad, p.nombre))
```
Preferencia pythonic: **comprensiones** en vez de `map/filter` cuando son más legibles.

### 4.1 Closures
```python
def contador(inicio=0):
    cuenta = inicio
    def siguiente():
        nonlocal cuenta
        cuenta += 1
        return cuenta
    return siguiente

c = contador(10)
c(), c(), c()     # 11, 12, 13   ← `cuenta` vive en el closure, no en el stack
```
### 4.2 Fábricas de funciones
```python
def multiplicador(k):
    return lambda x: x * k

doble = multiplicador(2); triple = multiplicador(3)
```
**Trampa:** closures en bucles capturan la *variable*, no el valor.
```python
fs = [lambda: i for i in range(3)]
[f() for f in fs]                   # [2, 2, 2] ❌
fs = [lambda i=i: i for i in range(3)]
[f() for f in fs]                   # [0, 1, 2] ✅
```
### 4.3 Decoradores
```python
import time, functools

def cronometrar(f):
    @functools.wraps(f)
    def envoltura(*args, **kwargs):
        t0 = time.perf_counter()
        try:
            return f(*args, **kwargs)
        finally:
            dt = (time.perf_counter() - t0) * 1000
            print(f"{f.__name__} tardó {dt:.2f} ms")
    return envoltura

@cronometrar
def suma_grande(n):
    return sum(range(n))
```
`@cronometrar` equivale a `suma_grande = cronometrar(suma_grande)`.

### 4.4 Generadores e iteradores (evaluación perezosa)
```python
def leer_lineas(ruta):
    with open(ruta, encoding="utf-8") as f:
        for linea in f:                 # no carga todo el archivo en memoria
            yield linea.rstrip("\n")

total = sum(1 for l in leer_lineas("log.txt") if "ERROR" in l)
```
Clave para procesar archivos grandes (Proyecto 2).

## 5. Strings y texto en la práctica
```python
"  Hola Mundo ".strip().lower().split()    # ['hola', 'mundo']
", ".join(["a", "b"])                      # 'a, b'
f"{nombre:>10} {valor:8.2f}"               # formato alineado
"racecar" == "racecar"[::-1]               # palíndromo
import re
re.findall(r"\b\d{3}-\d{4}\b", texto)
```
Los strings son inmutables: concatenar en un bucle crea muchos objetos; usa `"".join(partes)`.

## 6. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Funciones de 80 líneas que leen, calculan e imprimen | Separa cálculo (puro) de I/O |
| Recursión sin caso base verificado | Define caso base primero y prueba con 0, 1 y negativo |
| `for i in range(len(xs))` | `for x in xs` / `enumerate(xs)` |
| Bucle con `list.append` para transformar | Comprensión |
| `except:` desnudo | Capturar la excepción específica |
| Variables globales para pasar estado | Parámetros y valores de retorno |
| Optimizar sin medir | `time.perf_counter`, `timeit`, profiler |

## 7. Ejercicios guiados
1. Implementa `suma_digitos(n)` recursiva y luego iterativa.
2. `es_palindromo("Anita lava la tina")` ignorando espacios y mayúsculas.
3. `potencia(base, exp)` en O(log n) con exponenciación rápida (divide y vencerás).
4. `componer(f, g)` que devuelva `h(x) = f(g(x))`.
5. Decorador `reintentar(n)` que reintente una función si lanza excepción.
6. Cuenta palabras de un archivo de 100 MB sin cargarlo completo (generadores).

## 8. Preguntas de entrevista técnica
1. Escribe `fib(n)` de tres formas y compara complejidades temporal y espacial.
2. ¿Qué es un closure? ¿Cuándo es útil?
3. Aplana una lista anidada sin recursión (pista: pila explícita).
4. ¿Por qué `[lambda: i for i in range(3)]` devuelve todos 2?
5. Diferencia entre lista, tupla, set y dict, y coste de `in` en cada una.
6. ¿Qué es un generador y qué ventaja de memoria aporta?
7. Invierte una cadena recursivamente. ¿Cuál es su complejidad de espacio?
8. ¿Qué pasa con `sorted(xs, key=...)` respecto a la estabilidad?

## 9. Autoevaluación
- Dibuja el árbol de llamadas de `fib(5)` con y sin memoización.
- Explica con una analogía qué es un closure.

**Anterior:** [modulo_01.md](modulo_01.md) · **Siguiente:** [modulo_03.md](modulo_03.md)
