"""Laboratorio 3 — Recursión (Módulo 2).

Todas las funciones deben resolverse con RECURSIÓN (se permite un helper
interno recursivo). Define primero el caso base.
Ejecuta los tests:
    python -m unittest test_lab03_recursion -v
"""


def factorial(n: int) -> int:
    """n! recursivo. factorial(0) == 1. Lanza ValueError si n < 0."""
    raise NotImplementedError("Completa factorial")


def suma_digitos(n: int) -> int:
    """Suma de los dígitos decimales de n >= 0, sin convertir a str.

    suma_digitos(493) -> 16
    Lanza ValueError si n < 0.
    Pista: n % 10 es el último dígito; n // 10 es el resto.
    """
    raise NotImplementedError("Completa suma_digitos")


def fib(n: int) -> int:
    """n-ésimo número de Fibonacci (fib(0)=0, fib(1)=1) en O(n).

    Debe poder calcular fib(90) al instante: usa memoización.
    Lanza ValueError si n < 0.
    """
    raise NotImplementedError("Completa fib")


def aplanar(lista: list) -> list:
    """Aplana listas anidadas a cualquier profundidad.

    aplanar([1, [2, [3, 4]], 5]) -> [1, 2, 3, 4, 5]
    aplanar([]) -> []     aplanar([[], [[]]]) -> []
    No modifica la lista original.
    """
    raise NotImplementedError("Completa aplanar")


def potencia_rapida(base: int, exp: int) -> int:
    """base ** exp con exponenciación rápida: O(log exp) multiplicaciones.

    potencia_rapida(2, 10) -> 1024     potencia_rapida(5, 0) -> 1
    Lanza ValueError si exp < 0. No uses ** ni pow().
    Idea: base^exp = (base^(exp//2))^2, y si exp es impar, × base.
    """
    raise NotImplementedError("Completa potencia_rapida")


def permutaciones(items: list) -> list:
    """Todas las permutaciones de `items` (lista de listas).

    El orden de salida debe respetar el orden de aparición:
      permutaciones([1, 2, 3]) ->
        [[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]
    permutaciones([]) -> [[]]
    """
    raise NotImplementedError("Completa permutaciones")


def subconjuntos(items: list) -> list:
    """Todos los subconjuntos (conjunto potencia) como listas.

    subconjuntos([1, 2]) devuelve 4 listas: [], [1], [2], [1, 2] (en cualquier
    orden). subconjuntos([]) -> [[]]. Total: 2**len(items).
    """
    raise NotImplementedError("Completa subconjuntos")


def hanoi(n: int, origen: str = "A", destino: str = "C", auxiliar: str = "B") -> list:
    """Torres de Hanoi: lista de movimientos (desde, hasta) para pasar n discos.

    hanoi(1) -> [("A", "C")]
    hanoi(2) -> [("A", "B"), ("A", "C"), ("B", "C")]
    Debe devolver exactamente 2**n - 1 movimientos.
    """
    raise NotImplementedError("Completa hanoi")


def busqueda_binaria(xs: list, objetivo, lo: int = 0, hi: int = None) -> int:
    """Búsqueda binaria RECURSIVA en lista ordenada. Devuelve el índice de
    `objetivo` o -1 si no está. Complejidad O(log n).

    busqueda_binaria([1, 3, 5, 7, 9], 7) -> 3
    busqueda_binaria([], 1) -> -1
    Busca en el rango inclusivo [lo, hi]; si hi es None, hi = len(xs) - 1.
    """
    raise NotImplementedError("Completa busqueda_binaria")


def contar_cambio(monedas: list, monto: int) -> int:
    """Número de formas DISTINTAS de formar `monto` con las monedas dadas
    (cada moneda puede usarse ilimitadas veces; el orden no importa).

    contar_cambio([1, 2, 5], 5) -> 4      # 5 | 2+2+1 | 2+1+1+1 | 1+1+1+1+1
    contar_cambio([2], 3)       -> 0
    contar_cambio([1], 0)       -> 1      # una forma: no usar monedas
    Usa memoización para que contar_cambio([1, 2, 5, 10, 20, 50], 300) sea rápido.
    """
    raise NotImplementedError("Completa contar_cambio")
