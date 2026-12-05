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
    raise NotImplementedError('Completa n_reinas')

def generar_parentesis(n: int) -> list:
    """Todas las cadenas de n pares de paréntesis bien formadas, en orden
    alfabético ('(' < ')'). generar_parentesis(2) -> ["(())", "()()"];
    generar_parentesis(0) -> [""]. ValueError si n < 0. Backtracking: abre si
    quedan por abrir; cierra solo si hay más abiertos que cerrados.
    """
    raise NotImplementedError('Completa generar_parentesis')

def subconjunto_suma(items: list, objetivo: int):
    """Un subconjunto de `items` (enteros POSITIVOS, cada elemento se usa a lo
    sumo una vez) cuya suma sea `objetivo`, como lista de valores; o None si no
    existe. objetivo == 0 -> []. Usa backtracking con poda (ordena de mayor a
    menor y corta cuando la suma restante no alcanza).
    """
    raise NotImplementedError('Completa subconjunto_suma')

def max_actividades(intervalos: list) -> int:
    """Greedy: máximo número de intervalos (inicio, fin) que no se solapan.
    Un intervalo puede empezar exactamente cuando otro termina. Criterio:
    elegir siempre el que termina antes.
    max_actividades([(1,3),(2,4),(3,5)]) -> 2
    """
    raise NotImplementedError('Completa max_actividades')

def mochila(pesos: list, valores: list, capacidad: int) -> int:
    """Mochila 0/1: valor máximo sin superar la capacidad, cada objeto una vez.
    DP O(n * capacidad) con un solo arreglo. ValueError si las listas difieren
    en longitud. mochila([1,3,4,5],[1,4,5,7],7) -> 9
    """
    raise NotImplementedError('Completa mochila')

def lcs(a: str, b: str) -> int:
    """Longitud de la subsecuencia común más larga de a y b (no necesariamente
    contigua). lcs("ABCBDAB", "BDCABA") -> 4. DP O(len(a) * len(b)).
    """
    raise NotImplementedError('Completa lcs')

def distancia_edicion(a: str, b: str) -> int:
    """Distancia de Levenshtein: mínimo de inserciones, borrados y sustituciones
    para convertir a en b. distancia_edicion("kitten", "sitting") -> 3.
    """
    raise NotImplementedError('Completa distancia_edicion')

def min_monedas(monedas: list, monto: int) -> int:
    """Mínimo de monedas (ilimitadas de cada denominación) para sumar monto;
    -1 si es imposible; 0 si monto == 0. Un greedy NO sirve en general:
    min_monedas([1, 3, 4], 6) -> 2 (3+3). DP O(monto * len(monedas)).
    """
    raise NotImplementedError('Completa min_monedas')

def lis(xs: list) -> int:
    """Longitud de la subsecuencia estrictamente creciente más larga, en
    O(n log n) con búsqueda binaria (técnica de 'patience sorting').
    lis([10, 9, 2, 5, 3, 7, 101, 18]) -> 4
    """
    raise NotImplementedError('Completa lis')

def caminos_grid(filas: int, columnas: int, obstaculos=frozenset()) -> int:
    """Caminos de (0, 0) a (filas-1, columnas-1) moviendo solo ABAJO o
    DERECHA, evitando las celdas (r, c) de `obstaculos`. 0 si inicio o meta
    están bloqueados. DP O(filas * columnas).
    """
    raise NotImplementedError('Completa caminos_grid')
