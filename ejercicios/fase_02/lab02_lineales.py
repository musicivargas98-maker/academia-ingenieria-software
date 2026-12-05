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
        raise NotImplementedError('Completa Pila.__init__')

    def push(self, x) -> None:
        """Apila x."""
        raise NotImplementedError('Completa Pila.push')

    def pop(self):
        """Desapila y devuelve el tope. IndexError si está vacía."""
        raise NotImplementedError('Completa Pila.pop')

    def peek(self):
        """Devuelve el tope sin quitarlo. IndexError si está vacía."""
        raise NotImplementedError('Completa Pila.peek')

    def esta_vacia(self) -> bool:
        """True si no hay elementos."""
        raise NotImplementedError('Completa Pila.esta_vacia')

    def __len__(self) -> int:
        """Cantidad de elementos."""
        raise NotImplementedError('Completa Pila.__len__')

class ColaDosPilas:
    """Cola FIFO construida con DOS instancias de Pila (entrada y salida).

    encolar(x) es O(1); desencolar() es O(1) AMORTIZADO (trasvasa la pila de
    entrada a la de salida solo cuando la de salida está vacía).
    desencolar en cola vacía lanza IndexError. len(cola) = elementos.
    """

    def __init__(self):
        raise NotImplementedError('Completa ColaDosPilas.__init__')

    def encolar(self, x) -> None:
        """Añade x al final."""
        raise NotImplementedError('Completa ColaDosPilas.encolar')

    def desencolar(self):
        """Quita y devuelve el elemento más antiguo. IndexError si vacía."""
        raise NotImplementedError('Completa ColaDosPilas.desencolar')

    def __len__(self) -> int:
        """Cantidad de elementos."""
        raise NotImplementedError('Completa ColaDosPilas.__len__')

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
        raise NotImplementedError('Completa ListaEnlazada.__init__')

    def agregar_inicio(self, x) -> None:
        """Inserta x al principio."""
        raise NotImplementedError('Completa ListaEnlazada.agregar_inicio')

    def agregar_final(self, x) -> None:
        """Inserta x al final en O(1)."""
        raise NotImplementedError('Completa ListaEnlazada.agregar_final')

    def eliminar(self, valor) -> bool:
        """Elimina la primera aparición de valor. True si se eliminó."""
        raise NotImplementedError('Completa ListaEnlazada.eliminar')

    def invertir(self) -> None:
        """Invierte la lista en sitio."""
        raise NotImplementedError('Completa ListaEnlazada.invertir')

    def a_lista(self) -> list:
        """Valores en orden como list de Python."""
        raise NotImplementedError('Completa ListaEnlazada.a_lista')

    def __iter__(self):
        raise NotImplementedError('Completa ListaEnlazada.__iter__')

    def __len__(self) -> int:
        """Cantidad de nodos."""
        raise NotImplementedError('Completa ListaEnlazada.__len__')

def parentesis_balanceados(texto: str) -> bool:
    """True si (), [] y {} están bien balanceados y anidados; ignora el resto
    de caracteres. parentesis_balanceados("{[()]}") -> True; "(]" -> False.
    """
    raise NotImplementedError('Completa parentesis_balanceados')

def evaluar_postfija(tokens: list) -> int:
    """Evalúa una expresión en notación postfija con enteros y + - * /.
    La división TRUNCA hacia cero (7 / -2 -> -3). ZeroDivisionError si divide
    por 0. ValueError si la expresión es inválida (token raro, faltan o sobran
    operandos).

    evaluar_postfija(["2", "3", "4", "*", "+"]) -> 14
    """
    raise NotImplementedError('Completa evaluar_postfija')

def siguiente_mayor(xs: list) -> list:
    """Para cada posición, el primer valor estrictamente mayor a su derecha, o
    -1 si no existe. O(n) con una pila monótona.

    siguiente_mayor([2, 1, 5, 3, 4]) -> [5, 5, -1, 4, -1]
    """
    raise NotImplementedError('Completa siguiente_mayor')

def dos_sumas(xs: list, objetivo: int):
    """Devuelve una tupla (i, j) con i < j y xs[i] + xs[j] == objetivo, o None.
    Debe ser O(n) con un dict (no dos bucles anidados).
    """
    raise NotImplementedError('Completa dos_sumas')

def ventana_maxima_suma(xs: list, k: int) -> int:
    """Mayor suma de k elementos consecutivos (ventana deslizante, O(n)).
    ValueError si k <= 0 o k > len(xs).
    """
    raise NotImplementedError('Completa ventana_maxima_suma')

class LRUCache:
    """Caché con política Least-Recently-Used y capacidad fija.

    get(clave) -> valor o None (y marca la clave como la más reciente)
    put(clave, valor): inserta o actualiza (queda como la más reciente); si
    se supera la capacidad, expulsa la MENOS reciente.
    len(cache). capacidad <= 0 -> ValueError. Ambas operaciones O(1)
    (se permite collections.OrderedDict).
    """

    def __init__(self, capacidad: int):
        raise NotImplementedError('Completa LRUCache.__init__')

    def get(self, clave):
        """Valor asociado o None."""
        raise NotImplementedError('Completa LRUCache.get')

    def put(self, clave, valor) -> None:
        """Inserta/actualiza y expulsa si hace falta."""
        raise NotImplementedError('Completa LRUCache.put')

    def __len__(self) -> int:
        """Elementos almacenados."""
        raise NotImplementedError('Completa LRUCache.__len__')
