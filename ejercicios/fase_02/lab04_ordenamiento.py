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
    raise NotImplementedError('Completa merge_sort')

def quick_sort(xs: list) -> None:
    """Ordena `xs` EN SITIO (devuelve None). Debe soportar sin degradarse ni
    desbordar la pila: lista ya ordenada de 5000, inversa de 5000 y 5000
    elementos iguales. Pista: pivote aleatorio + partición en 3 zonas
    (<, ==, >) y recursión solo sobre la parte MÁS PEQUEÑA.
    """
    raise NotImplementedError('Completa quick_sort')

def lower_bound(xs: list, x) -> int:
    """Primer índice i con xs[i] >= x en una lista ordenada (len(xs) si todos
    son menores). O(log n), iterativa.
    """
    raise NotImplementedError('Completa lower_bound')

def upper_bound(xs: list, x) -> int:
    """Primer índice i con xs[i] > x en una lista ordenada. O(log n)."""
    raise NotImplementedError('Completa upper_bound')

def busqueda_binaria(xs: list, x) -> int:
    """Índice de la PRIMERA aparición de x en la lista ordenada, o -1.
    Pista: apóyate en lower_bound.
    """
    raise NotImplementedError('Completa busqueda_binaria')

def contar_inversiones(xs: list) -> int:
    """Número de pares (i < j) con xs[i] > xs[j] en O(n log n) (variante de
    merge sort). No modifica xs.
    contar_inversiones([2, 4, 1, 3, 5]) -> 3
    """
    raise NotImplementedError('Completa contar_inversiones')

def k_esimo_menor(xs: list, k: int):
    """El k-ésimo menor elemento (k = 1 es el mínimo) con Quickselect, O(n)
    esperado. ValueError si k no está en 1..len(xs). No modifica xs.
    Con duplicados cuenta cada repetición: k_esimo_menor([2, 2, 1], 2) -> 2.
    """
    raise NotImplementedError('Completa k_esimo_menor')

def ordenar_por_conteo(xs: list, maximo: int) -> list:
    """Counting sort: enteros en [0, maximo]. Devuelve lista nueva ordenada en
    O(n + maximo). ValueError si algún valor está fuera de rango.
    """
    raise NotImplementedError('Completa ordenar_por_conteo')

def raiz_entera(n: int) -> int:
    """floor(sqrt(n)) con búsqueda binaria sobre la respuesta (sin math.sqrt,
    math.isqrt ni **0.5, que fallan con enteros enormes). ValueError si n < 0.
    raiz_entera(10**40 + 1) -> 10**20
    """
    raise NotImplementedError('Completa raiz_entera')

def busqueda_en_rotado(xs: list, x) -> int:
    """Busca x en una lista ordenada y ROTADA (p. ej. [4,5,6,7,0,1,2]) de
    elementos distintos en O(log n). Devuelve el índice o -1.
    """
    raise NotImplementedError('Completa busqueda_en_rotado')
