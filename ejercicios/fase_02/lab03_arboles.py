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
        raise NotImplementedError('Completa BST.__init__')

    def insertar(self, k) -> bool:
        """Inserta k. False si ya existía."""
        raise NotImplementedError('Completa BST.insertar')

    def contiene(self, k) -> bool:
        """True si k está en el árbol."""
        raise NotImplementedError('Completa BST.contiene')

    def minimo(self):
        """Menor valor. ValueError si vacío."""
        raise NotImplementedError('Completa BST.minimo')

    def maximo(self):
        """Mayor valor. ValueError si vacío."""
        raise NotImplementedError('Completa BST.maximo')

    def altura(self) -> int:
        """Altura en nodos."""
        raise NotImplementedError('Completa BST.altura')

    def inorden(self) -> list:
        """Valores en orden ascendente (iterativo)."""
        raise NotImplementedError('Completa BST.inorden')

    def eliminar(self, k) -> bool:
        """Elimina k. True si existía."""
        raise NotImplementedError('Completa BST.eliminar')

    def __len__(self) -> int:
        """Cantidad de claves."""
        raise NotImplementedError('Completa BST.__len__')

def es_bst_valido(nodo, minimo=None, maximo=None) -> bool:
    """True si el árbol que cuelga de `nodo` cumple la propiedad BST (TODOS los
    de la izquierda < nodo < TODOS los de la derecha, no solo los hijos
    directos). Un árbol vacío (None) es válido. Estrictamente, sin duplicados.
    """
    raise NotImplementedError('Completa es_bst_valido')

class MinHeap:
    """Heap binario de mínimo sobre una lista.

    push(x) O(log n) · pop() -> mínimo O(log n) (IndexError si vacío)
    peek() -> mínimo sin quitar (IndexError si vacío) · len(heap)
    MinHeap.desde_lista(xs) -> heap construido en O(n) (heapify), sin
    modificar la lista original.
    """

    def __init__(self):
        raise NotImplementedError('Completa MinHeap.__init__')

    @classmethod
    def desde_lista(cls, xs):
        """Construye un heap en O(n)."""
        raise NotImplementedError('Completa MinHeap.desde_lista')

    def _subir(self, i):
        raise NotImplementedError('Completa MinHeap._subir')

    def _hundir(self, i):
        raise NotImplementedError('Completa MinHeap._hundir')

    def push(self, x) -> None:
        """Inserta x."""
        raise NotImplementedError('Completa MinHeap.push')

    def pop(self):
        """Extrae el mínimo. IndexError si vacío."""
        raise NotImplementedError('Completa MinHeap.pop')

    def peek(self):
        """Mínimo sin extraer. IndexError si vacío."""
        raise NotImplementedError('Completa MinHeap.peek')

    def __len__(self) -> int:
        """Cantidad de elementos."""
        raise NotImplementedError('Completa MinHeap.__len__')

def k_mayores(xs: list, k: int) -> list:
    """Los k valores más grandes de xs, de mayor a menor, en O(n log k)
    manteniendo un MinHeap de tamaño k. k <= 0 -> []; k >= len(xs) -> todos
    ordenados de mayor a menor. No modifica xs.
    """
    raise NotImplementedError('Completa k_mayores')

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
        raise NotImplementedError('Completa Trie.__init__')

    def insertar(self, palabra: str) -> None:
        """Agrega una palabra (idempotente)."""
        raise NotImplementedError('Completa Trie.insertar')

    def _buscar(self, texto):
        raise NotImplementedError('Completa Trie._buscar')

    def contiene(self, palabra: str) -> bool:
        """True si la palabra completa fue insertada."""
        raise NotImplementedError('Completa Trie.contiene')

    def tiene_prefijo(self, prefijo: str) -> bool:
        """True si alguna palabra empieza por prefijo."""
        raise NotImplementedError('Completa Trie.tiene_prefijo')

    def autocompletar(self, prefijo: str, k: int=10) -> list:
        """Hasta k palabras con ese prefijo, alfabéticas."""
        raise NotImplementedError('Completa Trie.autocompletar')

    def __len__(self) -> int:
        """Palabras distintas."""
        raise NotImplementedError('Completa Trie.__len__')

class UnionFind:
    """Conjuntos disjuntos sobre 0..n-1 con compresión de caminos y unión por
    tamaño (casi O(1) amortizado).

    find(a) -> representante · union(a, b) -> True si estaban en conjuntos
    distintos y los une · conectados(a, b) -> bool · componentes: int con la
    cantidad actual de conjuntos (atributo o propiedad).
    """

    def __init__(self, n: int):
        raise NotImplementedError('Completa UnionFind.__init__')

    def find(self, a: int) -> int:
        """Representante del conjunto de a (con compresión de caminos)."""
        raise NotImplementedError('Completa UnionFind.find')

    def union(self, a: int, b: int) -> bool:
        """Une los conjuntos. False si ya estaban unidos."""
        raise NotImplementedError('Completa UnionFind.union')

    def conectados(self, a: int, b: int) -> bool:
        """True si a y b están en el mismo conjunto."""
        raise NotImplementedError('Completa UnionFind.conectados')
