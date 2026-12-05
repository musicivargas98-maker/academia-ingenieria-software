"""Lab 1 · Lógica digital: de la compuerta NAND a una ALU (estilo Nand2Tetris).

Reglas del juego
----------------
* Un **bit** es el entero 0 o 1.  Un **bus** (palabra) es una lista de bits
  ordenada de MÁS significativo a MENOS significativo (big-endian).
* `nand` ya está dada: es la única compuerta "física".  Todo lo demás
  (not, and, or, xor, mux...) debes construirlo SOLO con llamadas a `nand`
  y a funciones que tú ya hayas construido.  No uses `and`, `or`, `not`,
  `&`, `|`, `^`, `~` de Python dentro de las compuertas.
* Los números enteros se codifican en **complemento a dos** de `ancho` bits.

Ejecuta los tests con:
    python -m unittest test_lab01_logica_digital -v
"""

def nand(a, b):
    """Compuerta primitiva NAND (ya implementada, no la modifiques)."""
    return 0 if a == 1 and b == 1 else 1

def not_(a):
    """NOT usando solo `nand`."""
    raise NotImplementedError('Completa not_')

def and_(a, b):
    """AND usando solo `nand` (y funciones ya construidas)."""
    raise NotImplementedError('Completa and_')

def or_(a, b):
    """OR usando solo `nand` (pista: De Morgan)."""
    raise NotImplementedError('Completa or_')

def xor_(a, b):
    """XOR usando solo `nand` (y funciones ya construidas)."""
    raise NotImplementedError('Completa xor_')

def mux(a, b, sel):
    """Multiplexor 2→1: devuelve `a` si sel == 0, `b` si sel == 1."""
    raise NotImplementedError('Completa mux')

def dmux(x, sel):
    """Demultiplexor 1→2: devuelve la tupla (a, b).

    Si sel == 0 la entrada sale por `a` (y b = 0); si sel == 1 sale por `b`.
    """
    raise NotImplementedError('Completa dmux')

def a_bits(n, ancho=16):
    """Convierte el entero `n` a una lista de `ancho` bits (complemento a dos).

    Rango válido: -2**(ancho-1) <= n <= 2**(ancho-1) - 1.
    Fuera de rango lanza ValueError.  Ejemplo: a_bits(5, 4) == [0, 1, 0, 1];
    a_bits(-1, 4) == [1, 1, 1, 1].
    """
    raise NotImplementedError('Completa a_bits')

def de_bits(bits, con_signo=True):
    """Inversa de `a_bits`. Con `con_signo=False` interpreta sin signo."""
    raise NotImplementedError('Completa de_bits')

def bus_not(bus):
    """Aplica NOT bit a bit a un bus."""
    raise NotImplementedError('Completa bus_not')

def bus_and(a, b):
    """AND bit a bit de dos buses del mismo ancho."""
    raise NotImplementedError('Completa bus_and')

def bus_mux(a, b, sel):
    """Multiplexor de buses: devuelve `a` si sel == 0, `b` si sel == 1."""
    raise NotImplementedError('Completa bus_mux')

def half_adder(a, b):
    """Semisumador: devuelve (suma, acarreo)."""
    raise NotImplementedError('Completa half_adder')

def full_adder(a, b, c):
    """Sumador completo: devuelve (suma, acarreo_salida)."""
    raise NotImplementedError('Completa full_adder')

def sumar_bus(a, b):
    """Sumador de propagación (ripple-carry) de dos buses del mismo ancho.

    Devuelve la lista de bits de la suma, descartando el acarreo final
    (aritmética módulo 2**ancho, como hace el hardware real).
    """
    raise NotImplementedError('Completa sumar_bus')

def incrementar_bus(a):
    """Devuelve a + 1 (módulo 2**ancho)."""
    raise NotImplementedError('Completa incrementar_bus')

def negar_bus(a):
    """Devuelve -a en complemento a dos: invertir bits y sumar 1."""
    raise NotImplementedError('Completa negar_bus')

def restar_bus(a, b):
    """Devuelve a - b (módulo 2**ancho)."""
    raise NotImplementedError('Completa restar_bus')

def es_cero(bus):
    """Devuelve 1 si TODOS los bits son 0, si no 0 (sin usar comparaciones de enteros)."""
    raise NotImplementedError('Completa es_cero')

def alu(x, y, zx, nx, zy, ny, f, no):
    """ALU de Nand2Tetris. `x`, `y` son buses; los demás, bits de control.

    Pasos, en orden:
      1. si zx: x = todo ceros        2. si nx: x = NOT x
      3. si zy: y = todo ceros        4. si ny: y = NOT y
      5. si f == 1: out = x + y  (si f == 0: out = x AND y)
      6. si no: out = NOT out
    Devuelve la tupla (out, zr, ng) donde zr = 1 si out es cero y
    ng = 1 si out es negativo (bit más significativo).
    """
    raise NotImplementedError('Completa alu')

class Registro:
    """Registro de `ancho` bits con señal de carga.

    * `Registro(ancho=16)`: inicia con todos los bits en 0.
    * `valor` (atributo): lista de bits ACTUAL (lo que se lee ahora).
    * `tick(entrada, carga)`: simula un flanco de reloj. La salida que se ve
      DURANTE este ciclo es el valor anterior; si `carga == 1` el registro
      guarda `entrada` para el ciclo siguiente.  Devuelve la salida del ciclo
      (el valor ANTES del flanco).
    """

    def __init__(self, ancho=16):
        raise NotImplementedError('Completa Registro.__init__')

    def tick(self, entrada, carga):
        raise NotImplementedError('Completa Registro.tick')

class Contador:
    """Contador de programa (PC) de `ancho` bits.

    `tick(entrada, carga, inc, reset)` devuelve el valor visible en el ciclo
    (el anterior) y calcula el siguiente con esta prioridad:
        reset > carga > inc > mantener.
    """

    def __init__(self, ancho=16):
        raise NotImplementedError('Completa Contador.__init__')

    def tick(self, entrada, carga, inc, reset):
        raise NotImplementedError('Completa Contador.tick')

class RAM:
    """Memoria de `palabras` posiciones de `ancho` bits.

    `ciclo(entrada, direccion, escribir)`: `direccion` es un entero.
    Devuelve el contenido de esa dirección ANTES del flanco; si
    `escribir == 1` la dirección queda con `entrada` para el ciclo siguiente.
    Dirección fuera de rango → IndexError.
    """

    def __init__(self, palabras=8, ancho=16):
        raise NotImplementedError('Completa RAM.__init__')

    def ciclo(self, entrada, direccion, escribir):
        raise NotImplementedError('Completa RAM.ciclo')
