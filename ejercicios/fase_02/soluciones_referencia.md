# Soluciones de referencia — Fase 2

> **No mires esto antes de intentarlo.** Regla: 45 minutos de intento real por reto (en algoritmos, dibuja primero en papel un ejemplo pequeño). Si te bloqueas, lee solo *Ideas clave*, vuelve a intentarlo y compara con el código al final.
>
> Cada bloque `python` bajo `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite, incluidas las pruebas de rendimiento).

Notación: *V* = vértices, *E* = aristas, *h* = altura del árbol, *k* = tamaño del resultado o parámetro.

**Cómo estudiar una solución:** (1) ¿cuál es el **invariante**? (2) ¿cuál es el **caso base**? (3) ¿qué complejidad tiene y por qué? (4) ¿qué entrada la rompería? Escribe tus respuestas en el Cuaderno Técnico de `index.html`.


---

## Lab 1 — Matemática discreta con código

**Ideas clave**
- **Lógica:** una fórmula con *n* variables tiene 2ⁿ asignaciones; `itertools.product` las enumera. Una tautología es cierta en todas (equivale a una demostración por tabla de verdad).
- **Binomial sin factoriales:** `r = r*(n-k+i)//i` mantiene siempre un entero exacto (el producto de *i* enteros consecutivos es divisible por *i*!). Usar `min(k, n-k)` reduce el trabajo por simetría.
- **Pascal:** cada elemento es la suma de los dos de arriba: `C(n,k) = C(n-1,k-1) + C(n-1,k)` (demostrable por conteo y por inducción).
- **Euclides extendido:** además del resto se llevan los coeficientes que expresan cada resto como combinación de `a` y `b`. Con él, el inverso modular es una línea.
- **Criba:** marcar desde `i*i` (los múltiplos menores ya los marcó un primo menor).

### Archivo: `lab01_discretas.py`
```python
"""Laboratorio 1 — Matemática discreta con código (Módulo 1).

Completa cada función reemplazando `raise NotImplementedError`.
Reglas: NO uses math.comb, math.gcd, math.perm ni librerías de combinatoria;
el objetivo es que implementes el algoritmo. Valida entradas (ValueError).

Ejecuta los tests:
    python -m unittest test_lab01_discretas -v
"""

from itertools import product


def es_tautologia(f, n: int) -> bool:
    """True si f(*valores) es verdadera para TODAS las 2**n asignaciones de n
    booleanos (f recibe n argumentos).

    es_tautologia(lambda p: p or not p, 1)  -> True
    es_tautologia(lambda p, q: p or q, 2)   -> False
    Pista: itertools.product((False, True), repeat=n).
    """
    return all(f(*valores) for valores in product((False, True), repeat=n))


def son_equivalentes(f, g, n: int) -> bool:
    """True si f y g (n booleanos cada una) dan el mismo valor de verdad en
    todas las asignaciones. Úsala para comprobar leyes de De Morgan o
    p -> q  ==  (not q) -> (not p).
    """
    return all(bool(f(*v)) == bool(g(*v)) for v in product((False, True), repeat=n))


def n_choose_k(n: int, k: int) -> int:
    """Coeficiente binomial C(n, k) en O(k) multiplicaciones, sin factoriales
    gigantes. C(n, k) = 0 si k > n. ValueError si n < 0 o k < 0.

    n_choose_k(5, 2) -> 10      n_choose_k(52, 5) -> 2598960
    """
    if n < 0 or k < 0:
        raise ValueError("n y k deben ser >= 0")
    if k > n:
        return 0
    k = min(k, n - k)
    resultado = 1
    for i in range(1, k + 1):
        resultado = resultado * (n - k + i) // i   # siempre divisible
    return resultado


def triangulo_pascal(filas: int) -> list:
    """Primeras `filas` filas del triángulo de Pascal construidas SUMANDO la
    fila anterior (no con n_choose_k).

    triangulo_pascal(4) -> [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1]]
    triangulo_pascal(0) -> []        ValueError si filas < 0.
    """
    if filas < 0:
        raise ValueError("filas debe ser >= 0")
    triangulo = []
    for i in range(filas):
        if i == 0:
            triangulo.append([1])
        else:
            previa = triangulo[-1]
            triangulo.append([1] + [previa[j] + previa[j + 1] for j in range(i - 1)] + [1])
    return triangulo


def permutaciones_k(n: int, k: int) -> int:
    """Número de ordenaciones de k elementos tomados de n: n!/(n-k)!.
    0 si k > n. ValueError si n < 0 o k < 0.

    permutaciones_k(5, 2) -> 20      permutaciones_k(4, 4) -> 24
    """
    if n < 0 or k < 0:
        raise ValueError("n y k deben ser >= 0")
    if k > n:
        return 0
    resultado = 1
    for i in range(k):
        resultado *= n - i
    return resultado


def catalan(n: int) -> int:
    """n-ésimo número de Catalan: C(2n, n) / (n + 1).
    catalan(0..6) -> 1, 1, 2, 5, 14, 42, 132. ValueError si n < 0.
    (Cuenta, p. ej., los paréntesis balanceados con n pares.)
    """
    if n < 0:
        raise ValueError("n debe ser >= 0")
    return n_choose_k(2 * n, n) // (n + 1)


def derangements(n: int) -> int:
    """Desórdenes de n elementos: permutaciones sin ningún punto fijo.
    Recurrencia: D(0)=1, D(1)=0, D(n) = (n-1) * (D(n-1) + D(n-2)).
    derangements(0..6) -> 1, 0, 1, 2, 9, 44, 265. ValueError si n < 0.
    """
    if n < 0:
        raise ValueError("n debe ser >= 0")
    a, b = 1, 0          # D(0), D(1)
    if n == 0:
        return a
    for i in range(2, n + 1):
        a, b = b, (i - 1) * (a + b)
    return b


def mcd(a: int, b: int) -> int:
    """Máximo común divisor por el algoritmo de Euclides (iterativo).
    Siempre >= 0; mcd(0, 0) == 0; admite negativos: mcd(-12, 18) == 6.
    """
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a


def euclides_extendido(a: int, b: int) -> tuple:
    """Devuelve (g, x, y) con g = mcd(a, b) y a*x + b*y == g (identidad de
    Bézout). Solo a, b >= 0 (ValueError si no).

    euclides_extendido(240, 46) -> (2, -9, 47)   # 240*(-9) + 46*47 = 2
    Cualquier (x, y) válido es aceptado por los tests.
    """
    if a < 0 or b < 0:
        raise ValueError("a y b deben ser >= 0")
    x0, y0, x1, y1 = 1, 0, 0, 1
    while b:
        q = a // b
        a, b = b, a - q * b
        x0, x1 = x1, x0 - q * x1
        y0, y1 = y1, y0 - q * y1
    return a, x0, y0


def inverso_modular(a: int, m: int) -> int:
    """x en [0, m) tal que (a * x) % m == 1. ValueError si m < 2 o si no existe
    (cuando mcd(a, m) != 1). Pista: euclides_extendido.

    inverso_modular(3, 11) -> 4
    """
    if m < 2:
        raise ValueError("m debe ser >= 2")
    g, x, _ = euclides_extendido(a % m, m)
    if g != 1:
        raise ValueError(f"{a} no tiene inverso módulo {m}")
    return x % m


def criba_primos(n: int) -> list:
    """Lista de primos <= n con la Criba de Eratóstenes, O(n log log n).
    criba_primos(20) -> [2, 3, 5, 7, 11, 13, 17, 19]; criba_primos(1) -> [].
    """
    if n < 2:
        return []
    es_primo = bytearray([1]) * (n + 1)
    es_primo[0] = es_primo[1] = 0
    i = 2
    while i * i <= n:
        if es_primo[i]:
            es_primo[i * i::i] = bytearray(len(es_primo[i * i::i]))
        i += 1
    return [i for i, p in enumerate(es_primo) if p]
```

**Complejidad**

| Función | Tiempo | Notas |
|---|---|---|
| `es_tautologia`, `son_equivalentes` | O(2ⁿ · costo de f) | inevitable por tabla de verdad |
| `n_choose_k` | O(k) multiplicaciones | enteros grandes crecen: cuenta por tamaño de bits |
| `triangulo_pascal(m)` | O(m²) | |
| `catalan`, `derangements`, `permutaciones_k` | O(n) | |
| `mcd`, `euclides_extendido` | O(log min(a,b)) | peor caso: Fibonacci consecutivos (Teorema de Lamé) |
| `criba_primos` | O(n log log n) tiempo, O(n) espacio | |


---

## Lab 2 — Estructuras lineales y hash

**Ideas clave**
- **Cola con dos pilas:** invertir dos veces conserva el orden. Cada elemento se mueve a lo sumo una vez entre pilas ⇒ O(1) **amortizado** por operación (método del contable: cada `encolar` paga por adelantado su futuro traslado).
- **Lista enlazada:** el puntero a la **cola** convierte `agregar_final` en O(1); el precio es mantenerlo bien en `eliminar` e `invertir`. El truco `actual.sig, previo, actual = previo, actual, actual.sig` re-enlaza en una asignación (el lado derecho se evalúa completo antes).
- **Pila monótona** (`siguiente_mayor`): cada índice entra y sale una vez ⇒ O(n) aunque haya un `while` anidado.
- **Hash** (`dos_sumas`): buscar el complemento en un `dict` baja de O(n²) a O(n) a costa de O(n) memoria.
- **LRU:** `OrderedDict` combina tabla hash + lista doblemente enlazada (la misma idea que implementarías a mano).

### Archivo: `lab02_lineales.py`
```python
"""Laboratorio 2 — Estructuras lineales y hash (Módulo 2).

Implementa las estructuras tú mismo. Reglas: nada de colecciones que ya
resuelven el reto (collections.deque en las pilas/colas, queue.Queue);
sí puedes usar list, dict y collections.OrderedDict donde se indique.

Ejecuta los tests:
    python -m unittest test_lab02_lineales -v
"""

from collections import OrderedDict


class Pila:
    """Pila LIFO sobre una lista.

    push(x), pop() -> x, peek() -> x (sin quitar), esta_vacia(), len(pila).
    pop y peek en pila vacía lanzan IndexError.
    """

    def __init__(self):
        self._items = []

    def push(self, x) -> None:
        """Apila x."""
        self._items.append(x)

    def pop(self):
        """Desapila y devuelve el tope. IndexError si está vacía."""
        if not self._items:
            raise IndexError("pop de pila vacía")
        return self._items.pop()

    def peek(self):
        """Devuelve el tope sin quitarlo. IndexError si está vacía."""
        if not self._items:
            raise IndexError("peek de pila vacía")
        return self._items[-1]

    def esta_vacia(self) -> bool:
        """True si no hay elementos."""
        return not self._items

    def __len__(self) -> int:
        """Cantidad de elementos."""
        return len(self._items)


class ColaDosPilas:
    """Cola FIFO construida con DOS instancias de Pila (entrada y salida).

    encolar(x) es O(1); desencolar() es O(1) AMORTIZADO (trasvasa la pila de
    entrada a la de salida solo cuando la de salida está vacía).
    desencolar en cola vacía lanza IndexError. len(cola) = elementos.
    """

    def __init__(self):
        self._entrada = Pila()
        self._salida = Pila()

    def encolar(self, x) -> None:
        """Añade x al final."""
        self._entrada.push(x)

    def desencolar(self):
        """Quita y devuelve el elemento más antiguo. IndexError si vacía."""
        if self._salida.esta_vacia():
            while not self._entrada.esta_vacia():
                self._salida.push(self._entrada.pop())
        if self._salida.esta_vacia():
            raise IndexError("desencolar de cola vacía")
        return self._salida.pop()

    def __len__(self) -> int:
        """Cantidad de elementos."""
        return len(self._entrada) + len(self._salida)


class _Nodo:
    def __init__(self, valor, sig=None):
        self.valor = valor
        self.sig = sig


class ListaEnlazada:
    """Lista simplemente enlazada con punteros a cabeza y cola.

    ListaEnlazada(iterable=()) · agregar_inicio(x) O(1) · agregar_final(x) O(1)
    eliminar(valor) -> bool (borra la primera aparición; True si existía)
    invertir() (EN SITIO, O(n), sin crear nodos nuevos) · a_lista() -> list
    __iter__ · __len__.
    Usa la clase auxiliar _Nodo (ya definida arriba; no la modifiques).
    Debe mantener bien la cola tras eliminar el último nodo o invertir.
    """

    def __init__(self, iterable=()):
        self._cabeza = None
        self._cola = None
        self._n = 0
        for x in iterable:
            self.agregar_final(x)

    def agregar_inicio(self, x) -> None:
        """Inserta x al principio."""
        nuevo = _Nodo(x, self._cabeza)
        self._cabeza = nuevo
        if self._cola is None:
            self._cola = nuevo
        self._n += 1

    def agregar_final(self, x) -> None:
        """Inserta x al final en O(1)."""
        nuevo = _Nodo(x)
        if self._cola is None:
            self._cabeza = self._cola = nuevo
        else:
            self._cola.sig = nuevo
            self._cola = nuevo
        self._n += 1

    def eliminar(self, valor) -> bool:
        """Elimina la primera aparición de valor. True si se eliminó."""
        previo, actual = None, self._cabeza
        while actual is not None:
            if actual.valor == valor:
                if previo is None:
                    self._cabeza = actual.sig
                else:
                    previo.sig = actual.sig
                if actual is self._cola:
                    self._cola = previo
                self._n -= 1
                return True
            previo, actual = actual, actual.sig
        return False

    def invertir(self) -> None:
        """Invierte la lista en sitio."""
        previo, actual = None, self._cabeza
        self._cola = self._cabeza
        while actual is not None:
            actual.sig, previo, actual = previo, actual, actual.sig
        self._cabeza = previo

    def a_lista(self) -> list:
        """Valores en orden como list de Python."""
        return list(self)

    def __iter__(self):
        actual = self._cabeza
        while actual is not None:
            yield actual.valor
            actual = actual.sig

    def __len__(self) -> int:
        """Cantidad de nodos."""
        return self._n


def parentesis_balanceados(texto: str) -> bool:
    """True si (), [] y {} están bien balanceados y anidados; ignora el resto
    de caracteres. parentesis_balanceados("{[()]}") -> True; "(]" -> False.
    """
    pares = {")": "(", "]": "[", "}": "{"}
    pila = []
    for c in texto:
        if c in "([{":
            pila.append(c)
        elif c in pares:
            if not pila or pila.pop() != pares[c]:
                return False
    return not pila


def evaluar_postfija(tokens: list) -> int:
    """Evalúa una expresión en notación postfija con enteros y + - * /.
    La división TRUNCA hacia cero (7 / -2 -> -3). ZeroDivisionError si divide
    por 0. ValueError si la expresión es inválida (token raro, faltan o sobran
    operandos).

    evaluar_postfija(["2", "3", "4", "*", "+"]) -> 14
    """
    pila = []
    for t in tokens:
        if t in ("+", "-", "*", "/"):
            if len(pila) < 2:
                raise ValueError("faltan operandos")
            b, a = pila.pop(), pila.pop()
            if t == "+":
                pila.append(a + b)
            elif t == "-":
                pila.append(a - b)
            elif t == "*":
                pila.append(a * b)
            else:
                if b == 0:
                    raise ZeroDivisionError("división por cero")
                q = abs(a) // abs(b)
                pila.append(q if (a < 0) == (b < 0) else -q)
        else:
            pila.append(int(t))      # ValueError si no es un entero
    if len(pila) != 1:
        raise ValueError("expresión inválida")
    return pila[0]


def siguiente_mayor(xs: list) -> list:
    """Para cada posición, el primer valor estrictamente mayor a su derecha, o
    -1 si no existe. O(n) con una pila monótona.

    siguiente_mayor([2, 1, 5, 3, 4]) -> [5, 5, -1, 4, -1]
    """
    resultado = [-1] * len(xs)
    pendientes = []                      # índices con valores decrecientes
    for i, x in enumerate(xs):
        while pendientes and xs[pendientes[-1]] < x:
            resultado[pendientes.pop()] = x
        pendientes.append(i)
    return resultado


def dos_sumas(xs: list, objetivo: int):
    """Devuelve una tupla (i, j) con i < j y xs[i] + xs[j] == objetivo, o None.
    Debe ser O(n) con un dict (no dos bucles anidados).
    """
    vistos = {}
    for j, x in enumerate(xs):
        if objetivo - x in vistos:
            return vistos[objetivo - x], j
        vistos.setdefault(x, j)
    return None


def ventana_maxima_suma(xs: list, k: int) -> int:
    """Mayor suma de k elementos consecutivos (ventana deslizante, O(n)).
    ValueError si k <= 0 o k > len(xs).
    """
    if k <= 0 or k > len(xs):
        raise ValueError("k fuera de rango")
    suma = sum(xs[:k])
    mejor = suma
    for i in range(k, len(xs)):
        suma += xs[i] - xs[i - k]
        mejor = max(mejor, suma)
    return mejor


class LRUCache:
    """Caché con política Least-Recently-Used y capacidad fija.

    get(clave) -> valor o None (y marca la clave como la más reciente)
    put(clave, valor): inserta o actualiza (queda como la más reciente); si
    se supera la capacidad, expulsa la MENOS reciente.
    len(cache). capacidad <= 0 -> ValueError. Ambas operaciones O(1)
    (se permite collections.OrderedDict).
    """

    def __init__(self, capacidad: int):
        if capacidad <= 0:
            raise ValueError("capacidad debe ser > 0")
        self._cap = capacidad
        self._datos = OrderedDict()

    def get(self, clave):
        """Valor asociado o None."""
        if clave not in self._datos:
            return None
        self._datos.move_to_end(clave)
        return self._datos[clave]

    def put(self, clave, valor) -> None:
        """Inserta/actualiza y expulsa si hace falta."""
        self._datos[clave] = valor
        self._datos.move_to_end(clave)
        if len(self._datos) > self._cap:
            self._datos.popitem(last=False)

    def __len__(self) -> int:
        """Elementos almacenados."""
        return len(self._datos)
```

**Complejidad**

| Estructura / función | Tiempo | Espacio |
|---|---|---|
| `Pila.push/pop/peek` | O(1) | O(n) |
| `ColaDosPilas.encolar/desencolar` | O(1) / O(1) amortizado (peor caso individual O(n)) | O(n) |
| `ListaEnlazada` insertar inicio/final | O(1) | O(n) |
| `ListaEnlazada.eliminar` | O(n) | O(1) |
| `ListaEnlazada.invertir` | O(n) | O(1) |
| `parentesis_balanceados`, `evaluar_postfija`, `siguiente_mayor` | O(n) | O(n) |
| `dos_sumas` | O(n) esperado | O(n) |
| `ventana_maxima_suma` | O(n) | O(1) |
| `LRUCache.get/put` | O(1) | O(capacidad) |


---

## Lab 3 — Árboles, heaps, tries y Union-Find

**Ideas clave**
- **BST:** la propiedad es *global*, no solo padre-hijo; por eso `es_bst_valido` propaga una cota `(minimo, maximo)` hacia abajo. Eliminar con dos hijos: sustituir por el **sucesor inorden** (mínimo del subárbol derecho) y borrarlo de allí.
- **Altura:** un BST sin balancear degenera en lista (O(n)) con claves ordenadas; AVL/Red-Black garantizan O(log n) con rotaciones (módulo 2).
- **Heap:** árbol completo guardado en un arreglo (`hijos de i: 2i+1, 2i+2`). `desde_lista` (heapify) es O(n), no O(n log n), porque la mayoría de nodos están cerca de las hojas y se hunden poco.
- **Top-k:** un min-heap de tamaño *k* descarta en O(log k) lo que no entra ⇒ O(n log k) y O(k) memoria.
- **Trie:** buscar cuesta O(longitud), independiente del nº de palabras; el autocompletado recorre en DFS con hijos ordenados (apilados al revés) para salir alfabético.
- **Union-Find:** compresión de caminos + unión por tamaño ⇒ O(α(n)) amortizado (inversa de Ackermann, ≤ 4 en la práctica); es el motor de Kruskal.

### Archivo: `lab03_arboles.py`
```python
"""Laboratorio 3 — Árboles, heaps, tries y Union-Find (Módulo 2).

Implementa las estructuras desde cero. Reglas: NO uses heapq ni bisect.
Ejecuta los tests:
    python -m unittest test_lab03_arboles -v
"""


class Nodo:
    """Nodo de árbol binario (ya definido; no lo modifiques)."""

    def __init__(self, valor, izq=None, der=None):
        self.valor = valor
        self.izq = izq
        self.der = der


class BST:
    """Árbol binario de búsqueda SIN duplicados. Expone `raiz` (Nodo o None).

    insertar(k) -> bool (False si ya estaba) · contiene(k) -> bool
    minimo() / maximo() -> valor (ValueError si está vacío)
    altura() -> int (vacío = 0, un nodo = 1)
    inorden() -> list ordenada · eliminar(k) -> bool (los 3 casos: hoja, un
    hijo, dos hijos con sucesor inorden) · len(arbol).
    """

    def __init__(self):
        self.raiz = None
        self._n = 0

    def insertar(self, k) -> bool:
        """Inserta k. False si ya existía."""
        if self.raiz is None:
            self.raiz = Nodo(k)
            self._n = 1
            return True
        actual = self.raiz
        while True:
            if k == actual.valor:
                return False
            lado = "izq" if k < actual.valor else "der"
            hijo = getattr(actual, lado)
            if hijo is None:
                setattr(actual, lado, Nodo(k))
                self._n += 1
                return True
            actual = hijo

    def contiene(self, k) -> bool:
        """True si k está en el árbol."""
        actual = self.raiz
        while actual is not None:
            if k == actual.valor:
                return True
            actual = actual.izq if k < actual.valor else actual.der
        return False

    def minimo(self):
        """Menor valor. ValueError si vacío."""
        if self.raiz is None:
            raise ValueError("árbol vacío")
        actual = self.raiz
        while actual.izq is not None:
            actual = actual.izq
        return actual.valor

    def maximo(self):
        """Mayor valor. ValueError si vacío."""
        if self.raiz is None:
            raise ValueError("árbol vacío")
        actual = self.raiz
        while actual.der is not None:
            actual = actual.der
        return actual.valor

    def altura(self) -> int:
        """Altura en nodos."""
        def h(n):
            return 0 if n is None else 1 + max(h(n.izq), h(n.der))
        return h(self.raiz)

    def inorden(self) -> list:
        """Valores en orden ascendente (iterativo)."""
        resultado, pila, actual = [], [], self.raiz
        while pila or actual is not None:
            while actual is not None:
                pila.append(actual)
                actual = actual.izq
            actual = pila.pop()
            resultado.append(actual.valor)
            actual = actual.der
        return resultado

    def eliminar(self, k) -> bool:
        """Elimina k. True si existía."""
        encontrado = []

        def quitar(nodo, valor):
            if nodo is None:
                return None
            if valor < nodo.valor:
                nodo.izq = quitar(nodo.izq, valor)
            elif valor > nodo.valor:
                nodo.der = quitar(nodo.der, valor)
            else:
                encontrado.append(True)
                if nodo.izq is None:
                    return nodo.der
                if nodo.der is None:
                    return nodo.izq
                sucesor = nodo.der
                while sucesor.izq is not None:
                    sucesor = sucesor.izq
                nodo.valor = sucesor.valor
                nodo.der = quitar(nodo.der, sucesor.valor)
            return nodo

        self.raiz = quitar(self.raiz, k)
        if encontrado:
            self._n -= 1
        return bool(encontrado)

    def __len__(self) -> int:
        """Cantidad de claves."""
        return self._n


def es_bst_valido(nodo, minimo=None, maximo=None) -> bool:
    """True si el árbol que cuelga de `nodo` cumple la propiedad BST (TODOS los
    de la izquierda < nodo < TODOS los de la derecha, no solo los hijos
    directos). Un árbol vacío (None) es válido. Estrictamente, sin duplicados.
    """
    if nodo is None:
        return True
    if minimo is not None and nodo.valor <= minimo:
        return False
    if maximo is not None and nodo.valor >= maximo:
        return False
    return (es_bst_valido(nodo.izq, minimo, nodo.valor)
            and es_bst_valido(nodo.der, nodo.valor, maximo))


class MinHeap:
    """Heap binario de mínimo sobre una lista.

    push(x) O(log n) · pop() -> mínimo O(log n) (IndexError si vacío)
    peek() -> mínimo sin quitar (IndexError si vacío) · len(heap)
    MinHeap.desde_lista(xs) -> heap construido en O(n) (heapify), sin
    modificar la lista original.
    """

    def __init__(self):
        self._a = []

    @classmethod
    def desde_lista(cls, xs):
        """Construye un heap en O(n)."""
        h = cls()
        h._a = list(xs)
        for i in range(len(h._a) // 2 - 1, -1, -1):
            h._hundir(i)
        return h

    def _subir(self, i):
        a = self._a
        while i > 0:
            p = (i - 1) // 2
            if a[i] < a[p]:
                a[i], a[p] = a[p], a[i]
                i = p
            else:
                break

    def _hundir(self, i):
        a, n = self._a, len(self._a)
        while True:
            menor, l, r = i, 2 * i + 1, 2 * i + 2
            if l < n and a[l] < a[menor]:
                menor = l
            if r < n and a[r] < a[menor]:
                menor = r
            if menor == i:
                return
            a[i], a[menor] = a[menor], a[i]
            i = menor

    def push(self, x) -> None:
        """Inserta x."""
        self._a.append(x)
        self._subir(len(self._a) - 1)

    def pop(self):
        """Extrae el mínimo. IndexError si vacío."""
        if not self._a:
            raise IndexError("pop de heap vacío")
        a = self._a
        a[0], a[-1] = a[-1], a[0]
        minimo = a.pop()
        if a:
            self._hundir(0)
        return minimo

    def peek(self):
        """Mínimo sin extraer. IndexError si vacío."""
        if not self._a:
            raise IndexError("peek de heap vacío")
        return self._a[0]

    def __len__(self) -> int:
        """Cantidad de elementos."""
        return len(self._a)


def k_mayores(xs: list, k: int) -> list:
    """Los k valores más grandes de xs, de mayor a menor, en O(n log k)
    manteniendo un MinHeap de tamaño k. k <= 0 -> []; k >= len(xs) -> todos
    ordenados de mayor a menor. No modifica xs.
    """
    if k <= 0:
        return []
    heap = MinHeap()
    for x in xs:
        if len(heap) < k:
            heap.push(x)
        elif x > heap.peek():
            heap.pop()
            heap.push(x)
    resultado = []
    while len(heap):
        resultado.append(heap.pop())
    return resultado[::-1]


class _NodoTrie:
    def __init__(self):
        self.hijos = {}
        self.es_palabra = False


class Trie:
    """Árbol de prefijos para cadenas.

    insertar(p) · contiene(p) (palabra completa) · tiene_prefijo(p)
    autocompletar(prefijo, k) -> hasta k palabras que empiezan por prefijo, en
    orden alfabético ascendente (prefijo vacío = todas) · len(trie) = palabras
    distintas. Buscar es O(longitud de la palabra).
    """

    def __init__(self):
        self._raiz = _NodoTrie()
        self._n = 0

    def insertar(self, palabra: str) -> None:
        """Agrega una palabra (idempotente)."""
        nodo = self._raiz
        for c in palabra:
            nodo = nodo.hijos.setdefault(c, _NodoTrie())
        if not nodo.es_palabra:
            nodo.es_palabra = True
            self._n += 1

    def _buscar(self, texto):
        nodo = self._raiz
        for c in texto:
            nodo = nodo.hijos.get(c)
            if nodo is None:
                return None
        return nodo

    def contiene(self, palabra: str) -> bool:
        """True si la palabra completa fue insertada."""
        nodo = self._buscar(palabra)
        return nodo is not None and nodo.es_palabra

    def tiene_prefijo(self, prefijo: str) -> bool:
        """True si alguna palabra empieza por prefijo."""
        return self._buscar(prefijo) is not None

    def autocompletar(self, prefijo: str, k: int = 10) -> list:
        """Hasta k palabras con ese prefijo, alfabéticas."""
        base = self._buscar(prefijo)
        resultado = []
        if base is None or k <= 0:
            return resultado
        pila = [(base, prefijo)]
        while pila and len(resultado) < k:
            nodo, texto = pila.pop()
            if nodo.es_palabra:
                resultado.append(texto)
            for c in sorted(nodo.hijos, reverse=True):
                pila.append((nodo.hijos[c], texto + c))
        return resultado

    def __len__(self) -> int:
        """Palabras distintas."""
        return self._n


class UnionFind:
    """Conjuntos disjuntos sobre 0..n-1 con compresión de caminos y unión por
    tamaño (casi O(1) amortizado).

    find(a) -> representante · union(a, b) -> True si estaban en conjuntos
    distintos y los une · conectados(a, b) -> bool · componentes: int con la
    cantidad actual de conjuntos (atributo o propiedad).
    """

    def __init__(self, n: int):
        self._padre = list(range(n))
        self._tam = [1] * n
        self.componentes = n

    def find(self, a: int) -> int:
        """Representante del conjunto de a (con compresión de caminos)."""
        raiz = a
        while self._padre[raiz] != raiz:
            raiz = self._padre[raiz]
        while self._padre[a] != raiz:
            self._padre[a], a = raiz, self._padre[a]
        return raiz

    def union(self, a: int, b: int) -> bool:
        """Une los conjuntos. False si ya estaban unidos."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._tam[ra] < self._tam[rb]:
            ra, rb = rb, ra
        self._padre[rb] = ra
        self._tam[ra] += self._tam[rb]
        self.componentes -= 1
        return True

    def conectados(self, a: int, b: int) -> bool:
        """True si a y b están en el mismo conjunto."""
        return self.find(a) == self.find(b)
```

**Complejidad**

| Estructura | Operación | Tiempo |
|---|---|---|
| BST | insertar / buscar / eliminar | O(h): O(log n) promedio, O(n) peor |
| BST | `inorden` | O(n) |
| `MinHeap` | push / pop | O(log n) |
| `MinHeap` | peek | O(1) |
| `MinHeap.desde_lista` | construcción | O(n) |
| `k_mayores` | | O(n log k) |
| `Trie` | insertar / contiene / prefijo | O(L) |
| `Trie.autocompletar` | | O(L + nodos visitados) |
| `UnionFind` | find / union | O(α(n)) amortizado |


---

## Lab 4 — Ordenamiento y búsqueda

**Ideas clave**
- **Merge sort:** estable porque en empates toma primero el de la izquierda (`<=`). Siempre O(n log n); coste: O(n) memoria auxiliar.
- **Quick sort robusto:** un pivote aleatorio evita el peor caso con entradas ordenadas; la partición en **3 zonas** (`<`, `==`, `>`) hace que los iguales no degraden a O(n²); recursar solo sobre la parte **pequeña** y iterar sobre la grande acota la pila a O(log n).
- **Bounds:** `lower_bound` es la plantilla universal de búsqueda binaria: invariante "la respuesta está en `[lo, hi]`"; con `hi = len(xs)` (exclusivo) se evitan casos especiales. Casi todo "busca el primero que cumple" se reduce a ella.
- **Inversiones:** durante la mezcla, cada vez que se toma un elemento de la derecha, **todos** los que quedan en la izquierda forman inversión con él.
- **Quickselect:** como quick sort pero descartando la mitad que no contiene al k-ésimo ⇒ O(n) esperado.
- **Counting sort:** no compara; rompe la cota Ω(n log n) de los ordenamientos por comparación porque explota que las claves son enteros acotados.
- **Rotado:** en cada paso al menos una mitad está ordenada; decide si `x` cae dentro de esa mitad.

### Archivo: `lab04_ordenamiento.py`
```python
"""Laboratorio 4 — Ordenamiento y búsqueda (Módulo 3).

Reglas: NO uses sorted(), list.sort(), heapq ni bisect dentro de las
funciones (sí en tus propias comprobaciones). Los tests miden rendimiento:
un algoritmo O(n^2) o una recursión sin control fallará.

Ejecuta los tests:
    python -m unittest test_lab04_ordenamiento -v
"""

import random


def merge_sort(xs: list) -> list:
    """Devuelve una lista NUEVA ordenada ascendentemente. Debe ser ESTABLE
    (en empates conserva el orden original) y O(n log n) en todos los casos.
    Elementos comparables con <=. No modifica la entrada.
    """
    if len(xs) <= 1:
        return list(xs)
    medio = len(xs) // 2
    izq, der = merge_sort(xs[:medio]), merge_sort(xs[medio:])
    resultado, i, j = [], 0, 0
    while i < len(izq) and j < len(der):
        if izq[i] <= der[j]:           # <= mantiene la estabilidad
            resultado.append(izq[i])
            i += 1
        else:
            resultado.append(der[j])
            j += 1
    resultado.extend(izq[i:])
    resultado.extend(der[j:])
    return resultado


def quick_sort(xs: list) -> None:
    """Ordena `xs` EN SITIO (devuelve None). Debe soportar sin degradarse ni
    desbordar la pila: lista ya ordenada de 5000, inversa de 5000 y 5000
    elementos iguales. Pista: pivote aleatorio + partición en 3 zonas
    (<, ==, >) y recursión solo sobre la parte MÁS PEQUEÑA.
    """
    def ordenar(lo, hi):
        while lo < hi:
            pivote = xs[random.randint(lo, hi)]
            lt, i, gt = lo, lo, hi
            while i <= gt:
                if xs[i] < pivote:
                    xs[lt], xs[i] = xs[i], xs[lt]
                    lt += 1
                    i += 1
                elif xs[i] > pivote:
                    xs[i], xs[gt] = xs[gt], xs[i]
                    gt -= 1
                else:
                    i += 1
            if lt - lo < hi - gt:
                ordenar(lo, lt - 1)
                lo = gt + 1
            else:
                ordenar(gt + 1, hi)
                hi = lt - 1

    ordenar(0, len(xs) - 1)


def lower_bound(xs: list, x) -> int:
    """Primer índice i con xs[i] >= x en una lista ordenada (len(xs) si todos
    son menores). O(log n), iterativa.
    """
    lo, hi = 0, len(xs)
    while lo < hi:
        medio = (lo + hi) // 2
        if xs[medio] < x:
            lo = medio + 1
        else:
            hi = medio
    return lo


def upper_bound(xs: list, x) -> int:
    """Primer índice i con xs[i] > x en una lista ordenada. O(log n)."""
    lo, hi = 0, len(xs)
    while lo < hi:
        medio = (lo + hi) // 2
        if xs[medio] <= x:
            lo = medio + 1
        else:
            hi = medio
    return lo


def busqueda_binaria(xs: list, x) -> int:
    """Índice de la PRIMERA aparición de x en la lista ordenada, o -1.
    Pista: apóyate en lower_bound.
    """
    i = lower_bound(xs, x)
    return i if i < len(xs) and xs[i] == x else -1


def contar_inversiones(xs: list) -> int:
    """Número de pares (i < j) con xs[i] > xs[j] en O(n log n) (variante de
    merge sort). No modifica xs.
    contar_inversiones([2, 4, 1, 3, 5]) -> 3
    """
    def ordenar(a):
        if len(a) <= 1:
            return a, 0
        medio = len(a) // 2
        izq, ci = ordenar(a[:medio])
        der, cd = ordenar(a[medio:])
        mezcla, i, j, cruzadas = [], 0, 0, 0
        while i < len(izq) and j < len(der):
            if izq[i] <= der[j]:
                mezcla.append(izq[i])
                i += 1
            else:
                mezcla.append(der[j])
                j += 1
                cruzadas += len(izq) - i
        mezcla.extend(izq[i:])
        mezcla.extend(der[j:])
        return mezcla, ci + cd + cruzadas

    return ordenar(list(xs))[1]


def k_esimo_menor(xs: list, k: int):
    """El k-ésimo menor elemento (k = 1 es el mínimo) con Quickselect, O(n)
    esperado. ValueError si k no está en 1..len(xs). No modifica xs.
    Con duplicados cuenta cada repetición: k_esimo_menor([2, 2, 1], 2) -> 2.
    """
    if not 1 <= k <= len(xs):
        raise ValueError("k fuera de rango")
    datos = list(xs)
    objetivo = k - 1
    while True:
        pivote = random.choice(datos)
        menores = [x for x in datos if x < pivote]
        iguales = [x for x in datos if x == pivote]
        if objetivo < len(menores):
            datos = menores
        elif objetivo < len(menores) + len(iguales):
            return pivote
        else:
            objetivo -= len(menores) + len(iguales)
            datos = [x for x in datos if x > pivote]


def ordenar_por_conteo(xs: list, maximo: int) -> list:
    """Counting sort: enteros en [0, maximo]. Devuelve lista nueva ordenada en
    O(n + maximo). ValueError si algún valor está fuera de rango.
    """
    cuentas = [0] * (maximo + 1)
    for x in xs:
        if not 0 <= x <= maximo:
            raise ValueError(f"{x} fuera de [0, {maximo}]")
        cuentas[x] += 1
    resultado = []
    for valor, c in enumerate(cuentas):
        resultado.extend([valor] * c)
    return resultado


def raiz_entera(n: int) -> int:
    """floor(sqrt(n)) con búsqueda binaria sobre la respuesta (sin math.sqrt,
    math.isqrt ni **0.5, que fallan con enteros enormes). ValueError si n < 0.
    raiz_entera(10**40 + 1) -> 10**20
    """
    if n < 0:
        raise ValueError("n debe ser >= 0")
    lo, hi = 0, n
    while lo < hi:
        medio = (lo + hi + 1) // 2
        if medio * medio <= n:
            lo = medio
        else:
            hi = medio - 1
    return lo


def busqueda_en_rotado(xs: list, x) -> int:
    """Busca x en una lista ordenada y ROTADA (p. ej. [4,5,6,7,0,1,2]) de
    elementos distintos en O(log n). Devuelve el índice o -1.
    """
    lo, hi = 0, len(xs) - 1
    while lo <= hi:
        medio = (lo + hi) // 2
        if xs[medio] == x:
            return medio
        if xs[lo] <= xs[medio]:                       # mitad izquierda ordenada
            if xs[lo] <= x < xs[medio]:
                hi = medio - 1
            else:
                lo = medio + 1
        else:                                         # mitad derecha ordenada
            if xs[medio] < x <= xs[hi]:
                lo = medio + 1
            else:
                hi = medio - 1
    return -1
```

**Complejidad**

| Algoritmo | Mejor | Promedio | Peor | Espacio | Estable |
|---|---|---|---|---|---|
| `merge_sort` | n log n | n log n | n log n | O(n) | sí |
| `quick_sort` (pivote aleatorio, 3 zonas) | n | n log n | n² (probabilidad despreciable) | O(log n) | no |
| `counting sort` | n+k | n+k | n+k | O(n+k) | sí (en su versión clásica) |
| `lower_bound` / búsqueda binaria | O(1) | O(log n) | O(log n) | O(1) | — |
| `k_esimo_menor` (quickselect) | n | n | n² | O(n) aquí | — |
| `contar_inversiones` | | | O(n log n) | O(n) | |


---

## Lab 5 — Backtracking, greedy y programación dinámica

**Ideas clave**
- **Backtracking = DFS sobre el árbol de decisiones + poda:** elegir → explorar → **deshacer**. Las N reinas guardan columnas y diagonales (`fila-col` y `fila+col` son constantes en cada diagonal) en conjuntos para comprobar conflictos en O(1).
- **Subset-sum:** ordenar de mayor a menor y mantener la **suma restante posible** permite cortar ramas imposibles (sin poda, 2²⁹ combinaciones).
- **Greedy válido** (actividades): elegir siempre la que **termina antes** deja el máximo espacio al resto; se demuestra por *argumento de intercambio*. Greedy **no** funciona para `min_monedas([1,3,4], 6)` (daría 4+1+1 = 3 monedas, el óptimo es 3+3).
- **DP:** (1) define el estado, (2) escribe la recurrencia, (3) caso base, (4) orden de cálculo, (5) reduce memoria si solo necesitas la fila previa. Mochila 0/1: recorrer la capacidad **hacia atrás** evita usar el mismo objeto dos veces.
- **LIS en O(n log n):** `colas[i]` guarda la menor cola posible de una subsecuencia creciente de longitud `i+1`; `bisect_left` mantiene la lista ordenada (estricto ⇒ `bisect_left`; no estricto ⇒ `bisect_right`).

### Archivo: `lab05_paradigmas.py`
```python
"""Laboratorio 5 — Backtracking, greedy y programación dinámica (Módulo 3).

Los tests miden rendimiento: una solución de fuerza bruta sin memoización o
sin poda no terminará a tiempo en los casos grandes.

Ejecuta los tests:
    python -m unittest test_lab05_paradigmas -v
"""

from bisect import bisect_left


def n_reinas(n: int) -> int:
    """Cantidad de formas de colocar n reinas en un tablero n x n sin que se
    ataquen (backtracking con conjuntos de columnas y diagonales ocupadas).
    n_reinas(1..8) -> 1, 0, 0, 2, 10, 4, 40, 92. ValueError si n < 1.
    """
    if n < 1:
        raise ValueError("n debe ser >= 1")
    cols, diag1, diag2 = set(), set(), set()

    def colocar(fila):
        if fila == n:
            return 1
        total = 0
        for c in range(n):
            if c in cols or fila - c in diag1 or fila + c in diag2:
                continue
            cols.add(c); diag1.add(fila - c); diag2.add(fila + c)
            total += colocar(fila + 1)
            cols.remove(c); diag1.remove(fila - c); diag2.remove(fila + c)
        return total

    return colocar(0)


def generar_parentesis(n: int) -> list:
    """Todas las cadenas de n pares de paréntesis bien formadas, en orden
    alfabético ('(' < ')'). generar_parentesis(2) -> ["(())", "()()"];
    generar_parentesis(0) -> [""]. ValueError si n < 0. Backtracking: abre si
    quedan por abrir; cierra solo si hay más abiertos que cerrados.
    """
    if n < 0:
        raise ValueError("n debe ser >= 0")
    resultado = []

    def construir(actual, abiertos, cerrados):
        if len(actual) == 2 * n:
            resultado.append("".join(actual))
            return
        if abiertos < n:
            actual.append("(")
            construir(actual, abiertos + 1, cerrados)
            actual.pop()
        if cerrados < abiertos:
            actual.append(")")
            construir(actual, abiertos, cerrados + 1)
            actual.pop()

    construir([], 0, 0)
    return resultado


def subconjunto_suma(items: list, objetivo: int):
    """Un subconjunto de `items` (enteros POSITIVOS, cada elemento se usa a lo
    sumo una vez) cuya suma sea `objetivo`, como lista de valores; o None si no
    existe. objetivo == 0 -> []. Usa backtracking con poda (ordena de mayor a
    menor y corta cuando la suma restante no alcanza).
    """
    datos = sorted(items, reverse=True)
    restante = [0] * (len(datos) + 1)
    for i in range(len(datos) - 1, -1, -1):
        restante[i] = restante[i + 1] + datos[i]
    elegido = []

    def buscar(i, falta):
        if falta == 0:
            return True
        if i == len(datos) or restante[i] < falta:
            return False
        if datos[i] <= falta:
            elegido.append(datos[i])
            if buscar(i + 1, falta - datos[i]):
                return True
            elegido.pop()
        return buscar(i + 1, falta)

    return list(elegido) if buscar(0, objetivo) else None


def max_actividades(intervalos: list) -> int:
    """Greedy: máximo número de intervalos (inicio, fin) que no se solapan.
    Un intervalo puede empezar exactamente cuando otro termina. Criterio:
    elegir siempre el que termina antes.
    max_actividades([(1,3),(2,4),(3,5)]) -> 2
    """
    ultimo_fin, cuenta = None, 0
    for inicio, fin in sorted(intervalos, key=lambda t: t[1]):
        if ultimo_fin is None or inicio >= ultimo_fin:
            cuenta += 1
            ultimo_fin = fin
    return cuenta


def mochila(pesos: list, valores: list, capacidad: int) -> int:
    """Mochila 0/1: valor máximo sin superar la capacidad, cada objeto una vez.
    DP O(n * capacidad) con un solo arreglo. ValueError si las listas difieren
    en longitud. mochila([1,3,4,5],[1,4,5,7],7) -> 9
    """
    if len(pesos) != len(valores):
        raise ValueError("pesos y valores deben tener la misma longitud")
    dp = [0] * (capacidad + 1)
    for peso, valor in zip(pesos, valores):
        for c in range(capacidad, peso - 1, -1):
            dp[c] = max(dp[c], dp[c - peso] + valor)
    return dp[capacidad]


def lcs(a: str, b: str) -> int:
    """Longitud de la subsecuencia común más larga de a y b (no necesariamente
    contigua). lcs("ABCBDAB", "BDCABA") -> 4. DP O(len(a) * len(b)).
    """
    previa = [0] * (len(b) + 1)
    for ca in a:
        actual = [0]
        for j, cb in enumerate(b, start=1):
            actual.append(previa[j - 1] + 1 if ca == cb else max(previa[j], actual[j - 1]))
        previa = actual
    return previa[-1]


def distancia_edicion(a: str, b: str) -> int:
    """Distancia de Levenshtein: mínimo de inserciones, borrados y sustituciones
    para convertir a en b. distancia_edicion("kitten", "sitting") -> 3.
    """
    previa = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        actual = [i]
        for j, cb in enumerate(b, start=1):
            actual.append(min(previa[j] + 1, actual[j - 1] + 1, previa[j - 1] + (ca != cb)))
        previa = actual
    return previa[-1]


def min_monedas(monedas: list, monto: int) -> int:
    """Mínimo de monedas (ilimitadas de cada denominación) para sumar monto;
    -1 si es imposible; 0 si monto == 0. Un greedy NO sirve en general:
    min_monedas([1, 3, 4], 6) -> 2 (3+3). DP O(monto * len(monedas)).
    """
    inf = float("inf")
    dp = [0] + [inf] * monto
    for m in range(1, monto + 1):
        for c in monedas:
            if c <= m and dp[m - c] + 1 < dp[m]:
                dp[m] = dp[m - c] + 1
    return -1 if dp[monto] == inf else dp[monto]


def lis(xs: list) -> int:
    """Longitud de la subsecuencia estrictamente creciente más larga, en
    O(n log n) con búsqueda binaria (técnica de 'patience sorting').
    lis([10, 9, 2, 5, 3, 7, 101, 18]) -> 4
    """
    colas = []
    for x in xs:
        i = bisect_left(colas, x)
        if i == len(colas):
            colas.append(x)
        else:
            colas[i] = x
    return len(colas)


def caminos_grid(filas: int, columnas: int, obstaculos=frozenset()) -> int:
    """Caminos de (0, 0) a (filas-1, columnas-1) moviendo solo ABAJO o
    DERECHA, evitando las celdas (r, c) de `obstaculos`. 0 si inicio o meta
    están bloqueados. DP O(filas * columnas).
    """
    if (0, 0) in obstaculos or (filas - 1, columnas - 1) in obstaculos:
        return 0
    dp = [[0] * columnas for _ in range(filas)]
    dp[0][0] = 1
    for r in range(filas):
        for c in range(columnas):
            if (r, c) in obstaculos or (r == 0 and c == 0):
                continue
            dp[r][c] = (dp[r - 1][c] if r else 0) + (dp[r][c - 1] if c else 0)
    return dp[-1][-1]
```

**Complejidad**

| Función | Tiempo | Espacio |
|---|---|---|
| `n_reinas(n)` | O(n!) acotado por la poda | O(n) |
| `generar_parentesis(n)` | O(Catalan(n) · n) | O(n) pila |
| `subconjunto_suma` | O(2ⁿ) peor, mucho menos con poda | O(n) |
| `max_actividades` | O(n log n) | O(n) |
| `mochila` | O(n · W) *pseudopolinomial* | O(W) |
| `lcs`, `distancia_edicion` | O(n · m) | O(m) |
| `min_monedas` | O(monto · k) | O(monto) |
| `lis` | O(n log n) | O(n) |
| `caminos_grid` | O(f · c) | O(f · c) |


---

## Lab 6 — Grafos

**Ideas clave**
- **BFS** (cola) da distancias mínimas **en aristas**; **DFS** (pila) explora en profundidad. Marcar visitado al **extraer** (DFS) o al **encolar** (BFS) evita duplicados.
- **Sin recursión:** el límite de ~1000 llamadas de Python hace inviable el DFS recursivo en cadenas largas; la pila explícita es el equivalente seguro.
- **Orden topológico (Kahn):** los nodos con grado de entrada 0 pueden ir primero; al quitarlos se reducen los grados de sus vecinos. Si al final quedan nodos sin procesar ⇒ hay un **ciclo**. Es la base de *build systems* y planificadores de dependencias.
- **Dijkstra:** el nodo extraído del heap con menor distancia ya es **definitivo** (porque no hay pesos negativos). Evita *decrease-key* insertando duplicados y descartando los obsoletos al extraer (`if u in hecho: continue`). El contador de desempate impide comparar nodos no comparables.
- **Kruskal vs. Prim:** Kruskal ordena aristas y usa Union-Find (bueno en grafos dispersos); Prim crece desde un nodo con un heap (bueno en grafos densos). Ambos son *greedy* correctos por la **propiedad de corte**.
- **A\*:** Dijkstra guiado por `f = g + h`; con una heurística **admisible** (nunca sobreestima; Manhattan en grilla de 4 direcciones lo es) devuelve el camino óptimo expandiendo muchos menos nodos.

### Archivo: `lab06_grafos.py`
```python
"""Laboratorio 6 — Grafos (Módulo 4 / Proyecto 2 de la fase).

Representación: dict de adyacencia {nodo: [vecinos]} (sin pesos) o
{nodo: [(vecino, peso), ...]} (con pesos). Un nodo puede aparecer solo como
vecino (sin clave propia): trátalo con grafo.get(nodo, []).

Los tests usan grafos grandes: evita la recursión profunda (límite ~1000) en
las funciones que lo indiquen.

Ejecuta los tests:
    python -m unittest test_lab06_grafos -v
"""

import heapq
import math
from collections import deque


def bfs_distancias(grafo: dict, origen) -> dict:
    """Distancia mínima (en aristas) desde `origen` a cada nodo alcanzable.
    Incluye el origen con 0; los inalcanzables NO aparecen. Usa una cola.
    """
    dist = {origen: 0}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for v in grafo.get(u, []):
            if v not in dist:
                dist[v] = dist[u] + 1
                cola.append(v)
    return dist


def dfs_orden(grafo: dict, origen) -> list:
    """Orden de visita en profundidad (preorden) desde origen, recorriendo los
    vecinos en el orden en que aparecen en la lista y SIN recursión (pila
    explícita). dfs_orden({1:[2,3],2:[4],3:[4],4:[]}, 1) -> [1, 2, 4, 3]
    """
    visitados, orden, pila = set(), [], [origen]
    while pila:
        u = pila.pop()
        if u in visitados:
            continue
        visitados.add(u)
        orden.append(u)
        for v in reversed(grafo.get(u, [])):
            if v not in visitados:
                pila.append(v)
    return orden


def componentes_conexas(grafo: dict) -> list:
    """Componentes conexas de un grafo NO dirigido (trata cada arista como
    bidireccional aunque solo esté listada en un sentido). Devuelve una lista
    de conjuntos (set) en cualquier orden; incluye nodos aislados y los que
    solo aparecen como vecinos.
    """
    vecinos = {}
    for u, lista in grafo.items():
        vecinos.setdefault(u, set())
        for v in lista:
            vecinos[u].add(v)
            vecinos.setdefault(v, set()).add(u)
    vistos, componentes = set(), []
    for inicio in vecinos:
        if inicio in vistos:
            continue
        comp, pila = {inicio}, [inicio]
        vistos.add(inicio)
        while pila:
            u = pila.pop()
            for v in vecinos[u]:
                if v not in vistos:
                    vistos.add(v)
                    comp.add(v)
                    pila.append(v)
        componentes.append(comp)
    return componentes


def orden_topologico(grafo: dict) -> list:
    """Orden de los nodos de un grafo DIRIGIDO acíclico en que cada arista
    u -> v tiene a u antes que v (algoritmo de Kahn con grados de entrada).
    Incluye todos los nodos. ValueError si hay un ciclo. Sin recursión.
    """
    grado = {}
    for u, lista in grafo.items():
        grado.setdefault(u, 0)
        for v in lista:
            grado[v] = grado.get(v, 0) + 1
    cola = deque(u for u, g in grado.items() if g == 0)
    orden = []
    while cola:
        u = cola.popleft()
        orden.append(u)
        for v in grafo.get(u, []):
            grado[v] -= 1
            if grado[v] == 0:
                cola.append(v)
    if len(orden) != len(grado):
        raise ValueError("el grafo tiene un ciclo")
    return orden


def tiene_ciclo_dirigido(grafo: dict) -> bool:
    """True si el grafo dirigido contiene un ciclo. Sin recursión (debe resistir
    una cadena de 3000 nodos). Pista: reutiliza orden_topologico.
    """
    try:
        orden_topologico(grafo)
        return False
    except ValueError:
        return True


def dijkstra(grafo: dict, origen) -> dict:
    """Distancias mínimas desde origen en un grafo con pesos NO negativos
    {u: [(v, peso), ...]}, con un heap. Los inalcanzables no aparecen.
    ValueError si algún peso es negativo.
    """
    for lista in grafo.values():
        for _, w in lista:
            if w < 0:
                raise ValueError("Dijkstra no admite pesos negativos")
    dist = {origen: 0}
    heap = [(0, 0, origen)]
    contador = 1                                    # desempate sin comparar nodos
    hecho = set()
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in hecho:
            continue
        hecho.add(u)
        for v, w in grafo.get(u, []):
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                heapq.heappush(heap, (nd, contador, v))
                contador += 1
    return dist


def camino_minimo(grafo: dict, origen, destino) -> tuple:
    """(distancia, camino) del camino de menor peso de origen a destino, con el
    camino como lista de nodos de origen a destino. Si no hay camino devuelve
    (math.inf, []). Si origen == destino -> (0, [origen]). Pesos >= 0.
    """
    dist = {origen: 0}
    previo = {}
    heap = [(0, 0, origen)]
    contador = 1
    hecho = set()
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in hecho:
            continue
        hecho.add(u)
        if u == destino:
            break
        for v, w in grafo.get(u, []):
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                previo[v] = u
                heapq.heappush(heap, (nd, contador, v))
                contador += 1
    if destino not in hecho:
        return math.inf, []
    camino = [destino]
    while camino[-1] != origen:
        camino.append(previo[camino[-1]])
    return dist[destino], camino[::-1]


def kruskal(n: int, aristas: list) -> tuple:
    """Árbol (o bosque) de expansión mínimo. Nodos 0..n-1; `aristas` es una
    lista de tuplas (peso, u, v) no dirigidas. Devuelve (peso_total,
    aristas_elegidas) con las elegidas como tuplas (peso, u, v). Ordena por
    peso y usa Union-Find (impleméntalo aquí, no lo importes).
    """
    padre = list(range(n))

    def find(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a

    total, elegidas = 0, []
    for peso, u, v in sorted(aristas):
        ru, rv = find(u), find(v)
        if ru != rv:
            padre[ru] = rv
            total += peso
            elegidas.append((peso, u, v))
    return total, elegidas


def prim(grafo: dict, inicio) -> int:
    """Peso total del árbol de expansión mínimo de la componente de `inicio` en
    un grafo no dirigido con pesos {u: [(v, peso), ...]} (cada arista aparece
    en ambos sentidos). Usa un heap. Si solo existe `inicio`, devuelve 0.
    """
    visitados = {inicio}
    heap = [(w, v) for v, w in grafo.get(inicio, [])]
    heapq.heapify(heap)
    total = 0
    while heap:
        w, v = heapq.heappop(heap)
        if v in visitados:
            continue
        visitados.add(v)
        total += w
        for x, wx in grafo.get(v, []):
            if x not in visitados:
                heapq.heappush(heap, (wx, x))
    return total


def a_estrella(mapa: list, inicio: tuple, meta: tuple) -> int:
    """Longitud del camino más corto (en pasos) entre dos celdas de un mapa de
    cadenas ('.' libre, '#' pared) moviéndose en 4 direcciones, con A* y la
    heurística de Manhattan. -1 si no hay camino. inicio y meta son (fila,
    columna). Si inicio o meta son pared -> -1.
    """
    filas, cols = len(mapa), len(mapa[0]) if mapa else 0

    def libre(r, c):
        return 0 <= r < filas and 0 <= c < cols and mapa[r][c] != "#"

    if not libre(*inicio) or not libre(*meta):
        return -1

    def h(r, c):
        return abs(r - meta[0]) + abs(c - meta[1])

    mejor = {inicio: 0}
    heap = [(h(*inicio), 0, inicio)]
    while heap:
        _, g, (r, c) = heapq.heappop(heap)
        if (r, c) == meta:
            return g
        if g > mejor.get((r, c), math.inf):
            continue
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if libre(nr, nc) and g + 1 < mejor.get((nr, nc), math.inf):
                mejor[(nr, nc)] = g + 1
                heapq.heappush(heap, (g + 1 + h(nr, nc), g + 1, (nr, nc)))
    return -1


def islas(mapa: list) -> int:
    """Cantidad de islas (componentes de '1' conectadas en 4 direcciones) en un
    mapa de cadenas con '1' tierra y '0' agua. Sin recursión (mapas de hasta
    300 x 300).
    """
    if not mapa:
        return 0
    filas, cols = len(mapa), len(mapa[0])
    vistos, cuenta = set(), 0
    for r in range(filas):
        for c in range(cols):
            if mapa[r][c] == "1" and (r, c) not in vistos:
                cuenta += 1
                vistos.add((r, c))
                pila = [(r, c)]
                while pila:
                    x, y = pila.pop()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < filas and 0 <= ny < cols and mapa[nx][ny] == "1" and (nx, ny) not in vistos:
                            vistos.add((nx, ny))
                            pila.append((nx, ny))
    return cuenta
```

**Complejidad**

| Algoritmo | Tiempo | Espacio |
|---|---|---|
| BFS / DFS / componentes / topológico | O(V + E) | O(V) |
| `dijkstra`, `camino_minimo` (heap binario) | O((V + E) log V) | O(V) |
| `kruskal` | O(E log E) | O(V) |
| `prim` (heap) | O(E log V) | O(V) |
| `a_estrella` | O(b^d) peor; en la práctica ≪ Dijkstra | O(V) |
| `islas` | O(filas · columnas) | O(filas · columnas) |
