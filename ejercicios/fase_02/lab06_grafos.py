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
    raise NotImplementedError('Completa bfs_distancias')

def dfs_orden(grafo: dict, origen) -> list:
    """Orden de visita en profundidad (preorden) desde origen, recorriendo los
    vecinos en el orden en que aparecen en la lista y SIN recursión (pila
    explícita). dfs_orden({1:[2,3],2:[4],3:[4],4:[]}, 1) -> [1, 2, 4, 3]
    """
    raise NotImplementedError('Completa dfs_orden')

def componentes_conexas(grafo: dict) -> list:
    """Componentes conexas de un grafo NO dirigido (trata cada arista como
    bidireccional aunque solo esté listada en un sentido). Devuelve una lista
    de conjuntos (set) en cualquier orden; incluye nodos aislados y los que
    solo aparecen como vecinos.
    """
    raise NotImplementedError('Completa componentes_conexas')

def orden_topologico(grafo: dict) -> list:
    """Orden de los nodos de un grafo DIRIGIDO acíclico en que cada arista
    u -> v tiene a u antes que v (algoritmo de Kahn con grados de entrada).
    Incluye todos los nodos. ValueError si hay un ciclo. Sin recursión.
    """
    raise NotImplementedError('Completa orden_topologico')

def tiene_ciclo_dirigido(grafo: dict) -> bool:
    """True si el grafo dirigido contiene un ciclo. Sin recursión (debe resistir
    una cadena de 3000 nodos). Pista: reutiliza orden_topologico.
    """
    raise NotImplementedError('Completa tiene_ciclo_dirigido')

def dijkstra(grafo: dict, origen) -> dict:
    """Distancias mínimas desde origen en un grafo con pesos NO negativos
    {u: [(v, peso), ...]}, con un heap. Los inalcanzables no aparecen.
    ValueError si algún peso es negativo.
    """
    raise NotImplementedError('Completa dijkstra')

def camino_minimo(grafo: dict, origen, destino) -> tuple:
    """(distancia, camino) del camino de menor peso de origen a destino, con el
    camino como lista de nodos de origen a destino. Si no hay camino devuelve
    (math.inf, []). Si origen == destino -> (0, [origen]). Pesos >= 0.
    """
    raise NotImplementedError('Completa camino_minimo')

def kruskal(n: int, aristas: list) -> tuple:
    """Árbol (o bosque) de expansión mínimo. Nodos 0..n-1; `aristas` es una
    lista de tuplas (peso, u, v) no dirigidas. Devuelve (peso_total,
    aristas_elegidas) con las elegidas como tuplas (peso, u, v). Ordena por
    peso y usa Union-Find (impleméntalo aquí, no lo importes).
    """
    raise NotImplementedError('Completa kruskal')

def prim(grafo: dict, inicio) -> int:
    """Peso total del árbol de expansión mínimo de la componente de `inicio` en
    un grafo no dirigido con pesos {u: [(v, peso), ...]} (cada arista aparece
    en ambos sentidos). Usa un heap. Si solo existe `inicio`, devuelve 0.
    """
    raise NotImplementedError('Completa prim')

def a_estrella(mapa: list, inicio: tuple, meta: tuple) -> int:
    """Longitud del camino más corto (en pasos) entre dos celdas de un mapa de
    cadenas ('.' libre, '#' pared) moviéndose en 4 direcciones, con A* y la
    heurística de Manhattan. -1 si no hay camino. inicio y meta son (fila,
    columna). Si inicio o meta son pared -> -1.
    """
    raise NotImplementedError('Completa a_estrella')

def islas(mapa: list) -> int:
    """Cantidad de islas (componentes de '1' conectadas en 4 direcciones) en un
    mapa de cadenas con '1' tierra y '0' agua. Sin recursión (mapas de hasta
    300 x 300).
    """
    raise NotImplementedError('Completa islas')
