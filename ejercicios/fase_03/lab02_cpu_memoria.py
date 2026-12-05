"""Lab 2 · CPU, ensamblador y caché.

Parte A — Una CPU didáctica de 16 bits con su ensamblador
---------------------------------------------------------
Registros: R0..R7 (R7 es el **stack pointer** SP; arranca en `tam_mem` y la
pila CRECE hacia direcciones menores).  Memoria: `tam_mem` palabras.
Todos los valores se guardan como enteros de 16 bits con signo
(complemento a dos): usa `envolver16` tras cada operación aritmética.

Sintaxis del ensamblador (no distingue mayúsculas; `;` inicia un comentario;
una etiqueta es `nombre:` y puede ir sola o antes de una instrucción):

    MOV  Rd, fuente        Rd = fuente           (fuente: Rn o entero, 0x.. permitido)
    ADD  Rd, fuente        Rd = Rd + fuente
    SUB  Rd, fuente        Rd = Rd - fuente
    MUL  Rd, fuente        Rd = Rd * fuente
    CMP  Ra, fuente        compara Ra - fuente y fija las banderas Z y N (no guarda)
    JMP  etiqueta          salto incondicional
    JE / JNE etiqueta      salta si Z / si no Z
    JL / JG  etiqueta      salta si N (menor) / si no N y no Z (mayor)
    LOAD Rd, [dir]         Rd = mem[dir]         ([dir] = [Rn], [Rn+k], [k])
    STORE [dir], fuente    mem[dir] = fuente
    PUSH fuente            SP -= 1; mem[SP] = fuente
    POP  Rd                Rd = mem[SP]; SP += 1
    CALL etiqueta          PUSH (pc+1); salta
    RET                    POP al pc
    PRINT fuente           agrega el valor a `salida`
    HALT                   detiene la CPU

Parte B — Simulador de caché
----------------------------
`Cache(num_conjuntos, vias, tam_linea)` simula una caché asociativa por
conjuntos con reemplazo LRU.  Con vias=1 es de correspondencia directa.

Ejecuta los tests con:
    python -m unittest test_lab02_cpu_memoria -v
"""
import re

class ErrorEnsamblador(Exception):
    """Programa fuente inválido (instrucción, registro o etiqueta desconocidos...)."""

class ErrorCPU(Exception):
    """Error en ejecución (memoria fuera de rango, pila vacía/desbordada, demasiados pasos)."""

def envolver16(n):
    """Reduce `n` al rango de 16 bits con signo [-32768, 32767] (módulo 2**16)."""
    raise NotImplementedError('Completa envolver16')

def ensamblar(texto):
    """Convierte el texto en `(programa, etiquetas)`.

    `programa` es una lista de tuplas `(OP, operandos)` con OP en mayúsculas y
    `operandos` una lista de cadenas ya normalizadas (mayúsculas, sin espacios
    internos en las direcciones).  `etiquetas` mapea nombre (minúsculas) →
    índice de instrucción.  Lanza `ErrorEnsamblador` ante: instrucción
    desconocida, número de operandos incorrecto, etiqueta repetida o no
    definida, o registro/operando inválido.
    """
    raise NotImplementedError('Completa ensamblar')

def _entero(s):
    raise NotImplementedError('Completa _entero')

class CPU:
    """CPU didáctica.

    Atributos que los tests leen: `regs` (lista de 8 enteros), `mem` (lista),
    `salida` (lista de valores impresos), `pasos` (instrucciones ejecutadas),
    `pc`, `z` y `n` (banderas, bool).
    """

    def __init__(self, tam_mem=256):
        raise NotImplementedError('Completa CPU.__init__')

    def reiniciar(self):
        """Pone registros y memoria a 0, SP (R7) = tam_mem, y vacía la salida."""
        raise NotImplementedError('Completa CPU.reiniciar')

    def cargar(self, texto):
        """Ensambla `texto` y deja la CPU lista para ejecutar desde la instrucción 0.

        Reinicia pc, pasos, banderas, salida y registros (SP vuelve a `tam_mem`),
        pero NO borra `mem`: así puedes escribir datos en la memoria antes o
        después de cargar el programa.  Propaga `ErrorEnsamblador`.
        """
        raise NotImplementedError('Completa CPU.cargar')

    def _valor(self, o):
        raise NotImplementedError('Completa CPU._valor')

    def _dir(self, o):
        raise NotImplementedError('Completa CPU._dir')

    def _escribir_reg(self, o, v):
        raise NotImplementedError('Completa CPU._escribir_reg')

    def _push(self, v):
        raise NotImplementedError('Completa CPU._push')

    def _pop(self):
        raise NotImplementedError('Completa CPU._pop')

    def paso(self):
        """Ejecuta UNA instrucción (fetch-decode-execute). Devuelve False si ya terminó."""
        raise NotImplementedError('Completa CPU.paso')

    def ejecutar(self, max_pasos=100000):
        """Corre hasta HALT (o hasta salir del programa). Devuelve `pasos`.

        Si se superan `max_pasos` instrucciones lanza `ErrorCPU` (bucle infinito).
        """
        raise NotImplementedError('Completa CPU.ejecutar')

def descomponer_direccion(direccion, tam_linea, num_conjuntos):
    """Devuelve `(etiqueta, indice, offset)` de una dirección de byte.

    offset = posición dentro de la línea; indice = conjunto; etiqueta = el resto.
    `tam_linea` y `num_conjuntos` son potencias de 2.
    """
    raise NotImplementedError('Completa descomponer_direccion')

class Cache:
    """Caché asociativa por conjuntos, política LRU, solo lecturas.

    Atributos: `aciertos`, `fallos` (enteros).  Método `acceder(direccion)`
    devuelve True si fue acierto (hit).  `tasa_aciertos()` devuelve
    aciertos/(aciertos+fallos) o 0.0 si no hubo accesos.
    `contenido(indice)` devuelve la lista de etiquetas del conjunto, de la
    menos a la más recientemente usada.
    """

    def __init__(self, num_conjuntos, vias, tam_linea):
        raise NotImplementedError('Completa Cache.__init__')

    def acceder(self, direccion):
        raise NotImplementedError('Completa Cache.acceder')

    def tasa_aciertos(self):
        raise NotImplementedError('Completa Cache.tasa_aciertos')

    def contenido(self, indice):
        raise NotImplementedError('Completa Cache.contenido')

def fallos_recorrido_matriz(n, por_filas, cache, tam_elemento=4):
    """Recorre una matriz n×n (row-major, base en la dirección 0) y devuelve los
    FALLOS de caché producidos por el recorrido (usa un `Cache` ya creado y vacío).

    por_filas=True  → for i: for j: acceder(M[i][j])
    por_filas=False → for j: for i: acceder(M[i][j])
    Dirección de M[i][j] = (i*n + j) * tam_elemento.
    """
    raise NotImplementedError('Completa fallos_recorrido_matriz')
