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
    raise NotImplementedError('Completa es_tautologia')

def son_equivalentes(f, g, n: int) -> bool:
    """True si f y g (n booleanos cada una) dan el mismo valor de verdad en
    todas las asignaciones. Úsala para comprobar leyes de De Morgan o
    p -> q  ==  (not q) -> (not p).
    """
    raise NotImplementedError('Completa son_equivalentes')

def n_choose_k(n: int, k: int) -> int:
    """Coeficiente binomial C(n, k) en O(k) multiplicaciones, sin factoriales
    gigantes. C(n, k) = 0 si k > n. ValueError si n < 0 o k < 0.

    n_choose_k(5, 2) -> 10      n_choose_k(52, 5) -> 2598960
    """
    raise NotImplementedError('Completa n_choose_k')

def triangulo_pascal(filas: int) -> list:
    """Primeras `filas` filas del triángulo de Pascal construidas SUMANDO la
    fila anterior (no con n_choose_k).

    triangulo_pascal(4) -> [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1]]
    triangulo_pascal(0) -> []        ValueError si filas < 0.
    """
    raise NotImplementedError('Completa triangulo_pascal')

def permutaciones_k(n: int, k: int) -> int:
    """Número de ordenaciones de k elementos tomados de n: n!/(n-k)!.
    0 si k > n. ValueError si n < 0 o k < 0.

    permutaciones_k(5, 2) -> 20      permutaciones_k(4, 4) -> 24
    """
    raise NotImplementedError('Completa permutaciones_k')

def catalan(n: int) -> int:
    """n-ésimo número de Catalan: C(2n, n) / (n + 1).
    catalan(0..6) -> 1, 1, 2, 5, 14, 42, 132. ValueError si n < 0.
    (Cuenta, p. ej., los paréntesis balanceados con n pares.)
    """
    raise NotImplementedError('Completa catalan')

def derangements(n: int) -> int:
    """Desórdenes de n elementos: permutaciones sin ningún punto fijo.
    Recurrencia: D(0)=1, D(1)=0, D(n) = (n-1) * (D(n-1) + D(n-2)).
    derangements(0..6) -> 1, 0, 1, 2, 9, 44, 265. ValueError si n < 0.
    """
    raise NotImplementedError('Completa derangements')

def mcd(a: int, b: int) -> int:
    """Máximo común divisor por el algoritmo de Euclides (iterativo).
    Siempre >= 0; mcd(0, 0) == 0; admite negativos: mcd(-12, 18) == 6.
    """
    raise NotImplementedError('Completa mcd')

def euclides_extendido(a: int, b: int) -> tuple:
    """Devuelve (g, x, y) con g = mcd(a, b) y a*x + b*y == g (identidad de
    Bézout). Solo a, b >= 0 (ValueError si no).

    euclides_extendido(240, 46) -> (2, -9, 47)   # 240*(-9) + 46*47 = 2
    Cualquier (x, y) válido es aceptado por los tests.
    """
    raise NotImplementedError('Completa euclides_extendido')

def inverso_modular(a: int, m: int) -> int:
    """x en [0, m) tal que (a * x) % m == 1. ValueError si m < 2 o si no existe
    (cuando mcd(a, m) != 1). Pista: euclides_extendido.

    inverso_modular(3, 11) -> 4
    """
    raise NotImplementedError('Completa inverso_modular')

def criba_primos(n: int) -> list:
    """Lista de primos <= n con la Criba de Eratóstenes, O(n log log n).
    criba_primos(20) -> [2, 3, 5, 7, 11, 13, 17, 19]; criba_primos(1) -> [].
    """
    raise NotImplementedError('Completa criba_primos')
