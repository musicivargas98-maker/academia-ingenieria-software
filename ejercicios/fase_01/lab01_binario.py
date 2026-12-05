"""Laboratorio 1 — Lógica, binario y bits (Módulo 1).

Completa cada función reemplazando `raise NotImplementedError`.
Reglas del reto:
  * NO uses bin(), hex(), int(x, base) ni format() con 'b'/'x' para convertir:
    el objetivo es que implementes el algoritmo tú mismo.
  * Valida las entradas y lanza ValueError cuando se indique.

Ejecuta los tests:
    python -m unittest test_lab01_binario -v
"""

import math


def a_binario(n: int) -> str:
    """Convierte un entero n >= 0 a su representación binaria sin prefijo.

    a_binario(0)   -> "0"
    a_binario(202) -> "11001010"
    Lanza ValueError si n < 0.
    Pista: divisiones sucesivas entre 2 (lee los restos al revés).
    """
    raise NotImplementedError("Completa a_binario")


def de_binario(s: str) -> int:
    """Convierte una cadena de '0'/'1' a entero.

    de_binario("11001010") -> 202
    Lanza ValueError si la cadena está vacía o contiene otro carácter.
    """
    raise NotImplementedError("Completa de_binario")


def a_hex(n: int) -> str:
    """Convierte n >= 0 a hexadecimal en MAYÚSCULAS y sin prefijo.

    a_hex(0) -> "0"      a_hex(255) -> "FF"      a_hex(202) -> "CA"
    Lanza ValueError si n < 0.
    """
    raise NotImplementedError("Completa a_hex")


def complemento_a_dos(n: int, bits: int = 8) -> str:
    """Devuelve el patrón de `bits` bits (complemento a dos) de n.

    complemento_a_dos(5)        -> "00000101"
    complemento_a_dos(-5)       -> "11111011"
    complemento_a_dos(-128)     -> "10000000"
    Lanza ValueError si n no cabe en el rango [-2**(bits-1), 2**(bits-1)-1].
    """
    raise NotImplementedError("Completa complemento_a_dos")


def de_complemento_a_dos(patron: str) -> int:
    """Interpreta un patrón binario como entero con signo (complemento a dos).

    de_complemento_a_dos("11111011") -> -5
    de_complemento_a_dos("01111111") -> 127
    El ancho es len(patron). Lanza ValueError si el patrón es inválido.
    """
    raise NotImplementedError("Completa de_complemento_a_dos")


def es_potencia_de_2(n: int) -> bool:
    """True si n es una potencia de 2 (1, 2, 4, 8...). Sin bucles ni logaritmos.

    Pista: un truco con n & (n - 1).
    """
    raise NotImplementedError("Completa es_potencia_de_2")


def contar_bits(n: int) -> int:
    """Cuenta cuántos bits valen 1 en n >= 0 (popcount).

    contar_bits(0b1011) -> 3
    Lanza ValueError si n < 0.
    """
    raise NotImplementedError("Completa contar_bits")


def bit_activo(n: int, i: int) -> bool:
    """True si el bit número i (0 = menos significativo) de n vale 1.

    bit_activo(0b100, 2) -> True
    Lanza ValueError si i < 0.
    """
    raise NotImplementedError("Completa bit_activo")


def xor(a: bool, b: bool) -> bool:
    """XOR lógico usando SOLO and, or y not (sin ^ ni !=).

    Pista: (a and not b) or (not a and b)
    """
    raise NotImplementedError("Completa xor")


def flotantes_casi_iguales(a: float, b: float, tolerancia: float = 1e-9) -> bool:
    """Compara floats de forma segura.

    flotantes_casi_iguales(0.1 + 0.2, 0.3) -> True
    Pista: math.isclose con abs_tol.
    """
    raise NotImplementedError("Completa flotantes_casi_iguales")


def bytes_utf8(texto: str) -> int:
    """Devuelve cuántos bytes ocupa `texto` codificado en UTF-8.

    bytes_utf8("a") -> 1    bytes_utf8("ñ") -> 2    bytes_utf8("😀") -> 4
    """
    raise NotImplementedError("Completa bytes_utf8")
