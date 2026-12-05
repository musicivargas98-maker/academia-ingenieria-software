# Soluciones de referencia — Fase 3

> **No mires esto antes de intentarlo.** Regla: 45 minutos de intento real por reto. Si te bloqueas, lee solo *Ideas clave*, vuelve a intentarlo y compara con el código al final.
>
> Cada bloque `python` bajo `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite completa, incluidas las pruebas concurrentes y de red local).

**Cómo estudiar una solución:** (1) ¿cuál es el **invariante** o la regla del hardware/protocolo que la hace correcta? (2) ¿qué pasa en el caso límite (vacío, lleno, desbordamiento, cliente malicioso)? (3) ¿qué recurso del SO consume (CPU, memoria, descriptores, hilos)? (4) ¿qué entrada o intercalado de hilos la rompería? Anota tus respuestas en el Cuaderno Técnico de `index.html`.

**Sobre C/Go/Rust:** estas soluciones están en Python para poder verificarlas en cualquier máquina sin compilador. Cada módulo de la fase propone reimplementar las piezas clave en C, Go o Rust (CS:APP, OSTEP) como ejercicio complementario.


---

## Lab 1 — Lógica digital: de NAND a una ALU

**Ideas clave**
- **NAND es universal:** `NOT(a) = NAND(a,a)`; `AND = NOT(NAND)`; `OR(a,b) = NAND(NOT a, NOT b)` (De Morgan); `XOR` cuesta 4 NAND: `n = NAND(a,b)` y `NAND(NAND(a,n), NAND(b,n))`.
- **Multiplexor** `mux = (a AND NOT sel) OR (b AND sel)`: es el "if" del hardware. La ALU entera es una cadena de muxes que *eligen* si una operación se aplica o no (`zx`, `nx`, `f`, `no`...).
- **Sumador:** `suma = a XOR b`, `acarreo = a AND b` (semisumador). Dos semisumadores + un OR forman el sumador completo; encadenar *n* da el sumador *ripple-carry* (latencia O(n): el acarreo se propaga bit a bit; los sumadores reales usan *carry-lookahead*).
- **Complemento a dos:** `-x = NOT(x) + 1`. La resta es suma con negación, y por eso la CPU no necesita un circuito restador. El desbordamiento es simplemente "tirar el acarreo final" (aritmética módulo 2ⁿ).
- **ALU de Nand2Tetris:** con 6 bits de control se obtienen 18 funciones útiles (`x+y`, `x-y`, `!x`, `x&y`, ...). `zr` y `ng` son las banderas que la CPU usa para los saltos condicionales.
- **Lógica secuencial:** el estado vive en *flip-flops*. Simulamos el reloj con `tick`: lo que ves en un ciclo es el valor guardado en el flanco anterior. El contador (PC) aplica la prioridad `reset > load > inc`, igual que el chip del libro.

### Archivo: `lab01_logica_digital.py`
```python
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
    return 0 if (a == 1 and b == 1) else 1


# --------------------------------------------------------------------------
# 1. Compuertas básicas construidas con NAND
# --------------------------------------------------------------------------
def not_(a):
    """NOT usando solo `nand`."""
    return nand(a, a)


def and_(a, b):
    """AND usando solo `nand` (y funciones ya construidas)."""
    return not_(nand(a, b))


def or_(a, b):
    """OR usando solo `nand` (pista: De Morgan)."""
    return nand(not_(a), not_(b))


def xor_(a, b):
    """XOR usando solo `nand` (y funciones ya construidas)."""
    n = nand(a, b)
    return nand(nand(a, n), nand(b, n))


def mux(a, b, sel):
    """Multiplexor 2→1: devuelve `a` si sel == 0, `b` si sel == 1."""
    return or_(and_(a, not_(sel)), and_(b, sel))


def dmux(x, sel):
    """Demultiplexor 1→2: devuelve la tupla (a, b).

    Si sel == 0 la entrada sale por `a` (y b = 0); si sel == 1 sale por `b`.
    """
    return and_(x, not_(sel)), and_(x, sel)


# --------------------------------------------------------------------------
# 2. Buses: conversión entero <-> bits (complemento a dos)
# --------------------------------------------------------------------------
def a_bits(n, ancho=16):
    """Convierte el entero `n` a una lista de `ancho` bits (complemento a dos).

    Rango válido: -2**(ancho-1) <= n <= 2**(ancho-1) - 1.
    Fuera de rango lanza ValueError.  Ejemplo: a_bits(5, 4) == [0, 1, 0, 1];
    a_bits(-1, 4) == [1, 1, 1, 1].
    """
    if not (-(1 << (ancho - 1)) <= n < (1 << (ancho - 1))):
        raise ValueError(f"{n} no cabe en {ancho} bits con signo")
    n &= (1 << ancho) - 1
    return [(n >> i) & 1 for i in range(ancho - 1, -1, -1)]


def de_bits(bits, con_signo=True):
    """Inversa de `a_bits`. Con `con_signo=False` interpreta sin signo."""
    valor = 0
    for b in bits:
        valor = valor * 2 + b
    if con_signo and bits and bits[0] == 1:
        valor -= 1 << len(bits)
    return valor


def bus_not(bus):
    """Aplica NOT bit a bit a un bus."""
    return [not_(b) for b in bus]


def bus_and(a, b):
    """AND bit a bit de dos buses del mismo ancho."""
    return [and_(x, y) for x, y in zip(a, b)]


def bus_mux(a, b, sel):
    """Multiplexor de buses: devuelve `a` si sel == 0, `b` si sel == 1."""
    return [mux(x, y, sel) for x, y in zip(a, b)]


# --------------------------------------------------------------------------
# 3. Aritmética
# --------------------------------------------------------------------------
def half_adder(a, b):
    """Semisumador: devuelve (suma, acarreo)."""
    return xor_(a, b), and_(a, b)


def full_adder(a, b, c):
    """Sumador completo: devuelve (suma, acarreo_salida)."""
    s1, c1 = half_adder(a, b)
    s2, c2 = half_adder(s1, c)
    return s2, or_(c1, c2)


def sumar_bus(a, b):
    """Sumador de propagación (ripple-carry) de dos buses del mismo ancho.

    Devuelve la lista de bits de la suma, descartando el acarreo final
    (aritmética módulo 2**ancho, como hace el hardware real).
    """
    resultado = []
    acarreo = 0
    for x, y in zip(reversed(a), reversed(b)):
        s, acarreo = full_adder(x, y, acarreo)
        resultado.append(s)
    return resultado[::-1]


def incrementar_bus(a):
    """Devuelve a + 1 (módulo 2**ancho)."""
    uno = [0] * (len(a) - 1) + [1]
    return sumar_bus(a, uno)


def negar_bus(a):
    """Devuelve -a en complemento a dos: invertir bits y sumar 1."""
    return incrementar_bus(bus_not(a))


def restar_bus(a, b):
    """Devuelve a - b (módulo 2**ancho)."""
    return sumar_bus(a, negar_bus(b))


def es_cero(bus):
    """Devuelve 1 si TODOS los bits son 0, si no 0 (sin usar comparaciones de enteros)."""
    acumulado = 0
    for b in bus:
        acumulado = or_(acumulado, b)
    return not_(acumulado)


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
    ceros = [0] * len(x)
    x = bus_mux(x, ceros, zx)
    x = bus_mux(x, bus_not(x), nx)
    y = bus_mux(y, ceros, zy)
    y = bus_mux(y, bus_not(y), ny)
    out = bus_mux(bus_and(x, y), sumar_bus(x, y), f)
    out = bus_mux(out, bus_not(out), no)
    return out, es_cero(out), out[0]


# --------------------------------------------------------------------------
# 4. Lógica secuencial (simulación por ciclos de reloj)
# --------------------------------------------------------------------------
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
        self.ancho = ancho
        self.valor = [0] * ancho

    def tick(self, entrada, carga):
        salida = list(self.valor)
        self.valor = bus_mux(self.valor, list(entrada), carga)
        return salida


class Contador:
    """Contador de programa (PC) de `ancho` bits.

    `tick(entrada, carga, inc, reset)` devuelve el valor visible en el ciclo
    (el anterior) y calcula el siguiente con esta prioridad:
        reset > carga > inc > mantener.
    """

    def __init__(self, ancho=16):
        self.ancho = ancho
        self.valor = [0] * ancho

    def tick(self, entrada, carga, inc, reset):
        salida = list(self.valor)
        siguiente = bus_mux(self.valor, incrementar_bus(self.valor), inc)
        siguiente = bus_mux(siguiente, list(entrada), carga)
        siguiente = bus_mux(siguiente, [0] * self.ancho, reset)
        self.valor = siguiente
        return salida


class RAM:
    """Memoria de `palabras` posiciones de `ancho` bits.

    `ciclo(entrada, direccion, escribir)`: `direccion` es un entero.
    Devuelve el contenido de esa dirección ANTES del flanco; si
    `escribir == 1` la dirección queda con `entrada` para el ciclo siguiente.
    Dirección fuera de rango → IndexError.
    """

    def __init__(self, palabras=8, ancho=16):
        self.ancho = ancho
        self.celdas = [[0] * ancho for _ in range(palabras)]

    def ciclo(self, entrada, direccion, escribir):
        if not 0 <= direccion < len(self.celdas):
            raise IndexError(direccion)
        salida = list(self.celdas[direccion])
        self.celdas[direccion] = bus_mux(self.celdas[direccion], list(entrada), escribir)
        return salida
```

**Complejidad**

| Componente | Latencia (profundidad de compuertas) | Compuertas NAND aprox. |
|---|---|---|
| `not_`, `and_`, `or_`, `xor_` | O(1) | 1, 2, 3, 4 |
| `mux` (1 bit) | O(1) | ≈ 7 |
| `sumar_bus` (n bits) | O(n) *ripple-carry* | ≈ 28·n |
| `alu` (n bits) | O(n) (domina el sumador) | ≈ 50·n |
| `Registro`, `RAM[k]` | O(1) por ciclo | n flip-flops / k·n flip-flops |


---

## Lab 2 — CPU, ensamblador y caché

**Ideas clave**
- **Ciclo fetch-decode-execute:** `paso()` lee `programa[pc]`, incrementa `pc` ANTES de ejecutar (así un salto simplemente lo sobrescribe) y despacha por operación. `HALT`/salir del programa detienen la máquina.
- **Banderas:** `CMP` no guarda resultado; solo fija `Z` y `N` con `a - b`. Los saltos condicionales leen esas banderas: `JL` = N, `JG` = no N y no Z. Así funciona `cmp`/`jl` en x86.
- **Pila y llamadas:** `CALL` empuja la dirección de retorno (`pc+1`) y salta; `RET` la saca. La pila **crece hacia abajo** desde el final de la memoria, por eso `SP = tam_mem` al inicio. La recursión del factorial funciona porque cada llamada guarda su `R0` con `PUSH`.
- **Desbordamiento:** `envolver16` reduce módulo 2¹⁶ al rango con signo; `32767 + 1 = -32768`. Es el mismo error silencioso que produce `int` en C.
- **Caché:** la dirección se parte en `[etiqueta | índice | offset]`. El índice elige el conjunto; la etiqueta distingue bloques que comparten conjunto. En correspondencia directa dos direcciones con el mismo índice se expulsan (*conflict miss*); con 2 vías conviven. LRU = mover al final en cada acierto y expulsar el primero.
- **Localidad:** recorrer por filas lee direcciones contiguas → 1 fallo por línea (16 enteros de 4 B en una línea de 64 B). Por columnas el *stride* de 256 B salta de línea en cada acceso y, como no caben las 64 líneas en la caché, **cada acceso falla**: 16× más fallos con el mismo trabajo.

### Archivo: `lab02_cpu_memoria.py`
```python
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
    return ((n + 32768) % 65536) - 32768


_REG = re.compile(r"^R([0-7])$")
_MEM = re.compile(r"^\[\s*(R[0-7]|-?(?:0X[0-9A-F]+|\d+))\s*(?:\+\s*(-?\d+))?\s*\]$")
_ARIDAD = {
    "MOV": 2, "ADD": 2, "SUB": 2, "MUL": 2, "CMP": 2, "JMP": 1, "JE": 1, "JNE": 1,
    "JL": 1, "JG": 1, "LOAD": 2, "STORE": 2, "PUSH": 1, "POP": 1, "CALL": 1,
    "RET": 0, "PRINT": 1, "HALT": 0,
}
_SALTOS = {"JMP", "JE", "JNE", "JL", "JG", "CALL"}


def ensamblar(texto):
    """Convierte el texto en `(programa, etiquetas)`.

    `programa` es una lista de tuplas `(OP, operandos)` con OP en mayúsculas y
    `operandos` una lista de cadenas ya normalizadas (mayúsculas, sin espacios
    internos en las direcciones).  `etiquetas` mapea nombre (minúsculas) →
    índice de instrucción.  Lanza `ErrorEnsamblador` ante: instrucción
    desconocida, número de operandos incorrecto, etiqueta repetida o no
    definida, o registro/operando inválido.
    """
    programa, etiquetas = [], {}
    for n_linea, crudo in enumerate(texto.splitlines(), 1):
        linea = crudo.split(";", 1)[0].strip()
        while True:
            m = re.match(r"^([A-Za-z_]\w*)\s*:\s*(.*)$", linea)
            if not m:
                break
            nombre = m.group(1).lower()
            if nombre in etiquetas:
                raise ErrorEnsamblador(f"línea {n_linea}: etiqueta repetida '{nombre}'")
            etiquetas[nombre] = len(programa)
            linea = m.group(2).strip()
        if not linea:
            continue
        partes = linea.split(None, 1)
        op = partes[0].upper()
        if op not in _ARIDAD:
            raise ErrorEnsamblador(f"línea {n_linea}: instrucción desconocida '{partes[0]}'")
        resto = partes[1] if len(partes) > 1 else ""
        operandos = [o.strip().upper().replace(" ", "") for o in resto.split(",")] if resto.strip() else []
        if len(operandos) != _ARIDAD[op]:
            raise ErrorEnsamblador(f"línea {n_linea}: {op} espera {_ARIDAD[op]} operando(s)")
        programa.append((op, operandos))
    for op, operandos in programa:
        if op in _SALTOS and operandos[0].lower() not in etiquetas:
            raise ErrorEnsamblador(f"etiqueta no definida '{operandos[0].lower()}'")
    # Validación de operandos no-etiqueta
    for op, operandos in programa:
        for i, o in enumerate(operandos):
            if op in _SALTOS:
                continue
            if _REG.match(o) or _entero(o) is not None or _MEM.match(o):
                continue
            raise ErrorEnsamblador(f"operando inválido '{o}' en {op}")
    return programa, etiquetas


def _entero(s):
    try:
        return int(s, 0)
    except ValueError:
        return None


class CPU:
    """CPU didáctica.

    Atributos que los tests leen: `regs` (lista de 8 enteros), `mem` (lista),
    `salida` (lista de valores impresos), `pasos` (instrucciones ejecutadas),
    `pc`, `z` y `n` (banderas, bool).
    """

    def __init__(self, tam_mem=256):
        self.tam_mem = tam_mem
        self.reiniciar()

    def reiniciar(self):
        """Pone registros y memoria a 0, SP (R7) = tam_mem, y vacía la salida."""
        self.regs = [0] * 8
        self.regs[7] = self.tam_mem
        self.mem = [0] * self.tam_mem
        self.salida = []
        self.pc = 0
        self.z = False
        self.n = False
        self.pasos = 0
        self.programa, self.etiquetas = [], {}
        self.detenida = False

    def cargar(self, texto):
        """Ensambla `texto` y deja la CPU lista para ejecutar desde la instrucción 0.

        Reinicia pc, pasos, banderas, salida y registros (SP vuelve a `tam_mem`),
        pero NO borra `mem`: así puedes escribir datos en la memoria antes o
        después de cargar el programa.  Propaga `ErrorEnsamblador`.
        """
        self.programa, self.etiquetas = ensamblar(texto)
        self.pc = 0
        self.pasos = 0
        self.detenida = False
        self.salida = []
        self.regs = [0] * 8
        self.regs[7] = self.tam_mem
        self.z = self.n = False

    # --- helpers ---------------------------------------------------------
    def _valor(self, o):
        m = _REG.match(o)
        if m:
            return self.regs[int(m.group(1))]
        return envolver16(int(o, 0))

    def _dir(self, o):
        m = _MEM.match(o)
        base = m.group(1)
        d = self.regs[int(base[1])] if base.startswith("R") else int(base, 0)
        d += int(m.group(2)) if m.group(2) else 0
        if not 0 <= d < self.tam_mem:
            raise ErrorCPU(f"dirección fuera de rango: {d}")
        return d

    def _escribir_reg(self, o, v):
        self.regs[int(o[1])] = envolver16(v)

    def _push(self, v):
        sp = self.regs[7] - 1
        if sp < 0:
            raise ErrorCPU("desbordamiento de pila")
        self.regs[7] = sp
        self.mem[sp] = envolver16(v)

    def _pop(self):
        sp = self.regs[7]
        if sp >= self.tam_mem:
            raise ErrorCPU("pila vacía")
        v = self.mem[sp]
        self.regs[7] = sp + 1
        return v

    def paso(self):
        """Ejecuta UNA instrucción (fetch-decode-execute). Devuelve False si ya terminó."""
        if self.detenida:
            return False
        if not 0 <= self.pc < len(self.programa):
            self.detenida = True          # caer fuera del programa = terminar
            return False
        op, a = self.programa[self.pc]
        self.pc += 1
        self.pasos += 1
        if op == "MOV":
            self._escribir_reg(a[0], self._valor(a[1]))
        elif op in ("ADD", "SUB", "MUL"):
            x, y = self._valor(a[0]), self._valor(a[1])
            self._escribir_reg(a[0], x + y if op == "ADD" else x - y if op == "SUB" else x * y)
        elif op == "CMP":
            d = envolver16(self._valor(a[0]) - self._valor(a[1]))
            self.z, self.n = d == 0, d < 0
        elif op == "JMP":
            self.pc = self.etiquetas[a[0].lower()]
        elif op == "JE" and self.z or op == "JNE" and not self.z \
                or op == "JL" and self.n or op == "JG" and not self.n and not self.z:
            self.pc = self.etiquetas[a[0].lower()]
        elif op == "LOAD":
            self._escribir_reg(a[0], self.mem[self._dir(a[1])])
        elif op == "STORE":
            self.mem[self._dir(a[0])] = self._valor(a[1])
        elif op == "PUSH":
            self._push(self._valor(a[0]))
        elif op == "POP":
            self._escribir_reg(a[0], self._pop())
        elif op == "CALL":
            self._push(self.pc)
            self.pc = self.etiquetas[a[0].lower()]
        elif op == "RET":
            self.pc = self._pop()
        elif op == "PRINT":
            self.salida.append(self._valor(a[0]))
        elif op == "HALT":
            self.detenida = True
        return True

    def ejecutar(self, max_pasos=100_000):
        """Corre hasta HALT (o hasta salir del programa). Devuelve `pasos`.

        Si se superan `max_pasos` instrucciones lanza `ErrorCPU` (bucle infinito).
        """
        while self.paso():
            if self.pasos > max_pasos:
                raise ErrorCPU("se excedió max_pasos (¿bucle infinito?)")
        return self.pasos


# --------------------------------------------------------------------------
# Parte B — Caché
# --------------------------------------------------------------------------
def descomponer_direccion(direccion, tam_linea, num_conjuntos):
    """Devuelve `(etiqueta, indice, offset)` de una dirección de byte.

    offset = posición dentro de la línea; indice = conjunto; etiqueta = el resto.
    `tam_linea` y `num_conjuntos` son potencias de 2.
    """
    offset = direccion % tam_linea
    bloque = direccion // tam_linea
    return bloque // num_conjuntos, bloque % num_conjuntos, offset


class Cache:
    """Caché asociativa por conjuntos, política LRU, solo lecturas.

    Atributos: `aciertos`, `fallos` (enteros).  Método `acceder(direccion)`
    devuelve True si fue acierto (hit).  `tasa_aciertos()` devuelve
    aciertos/(aciertos+fallos) o 0.0 si no hubo accesos.
    `contenido(indice)` devuelve la lista de etiquetas del conjunto, de la
    menos a la más recientemente usada.
    """

    def __init__(self, num_conjuntos, vias, tam_linea):
        self.num_conjuntos = num_conjuntos
        self.vias = vias
        self.tam_linea = tam_linea
        self.aciertos = 0
        self.fallos = 0
        self._conjuntos = [[] for _ in range(num_conjuntos)]

    def acceder(self, direccion):
        etiqueta, indice, _ = descomponer_direccion(direccion, self.tam_linea, self.num_conjuntos)
        conjunto = self._conjuntos[indice]
        if etiqueta in conjunto:
            conjunto.remove(etiqueta)
            conjunto.append(etiqueta)
            self.aciertos += 1
            return True
        self.fallos += 1
        if len(conjunto) >= self.vias:
            conjunto.pop(0)
        conjunto.append(etiqueta)
        return False

    def tasa_aciertos(self):
        total = self.aciertos + self.fallos
        return self.aciertos / total if total else 0.0

    def contenido(self, indice):
        return list(self._conjuntos[indice])


def fallos_recorrido_matriz(n, por_filas, cache, tam_elemento=4):
    """Recorre una matriz n×n (row-major, base en la dirección 0) y devuelve los
    FALLOS de caché producidos por el recorrido (usa un `Cache` ya creado y vacío).

    por_filas=True  → for i: for j: acceder(M[i][j])
    por_filas=False → for j: for i: acceder(M[i][j])
    Dirección de M[i][j] = (i*n + j) * tam_elemento.
    """
    antes = cache.fallos
    if por_filas:
        pares = ((i, j) for i in range(n) for j in range(n))
    else:
        pares = ((i, j) for j in range(n) for i in range(n))
    for i, j in pares:
        cache.acceder((i * n + j) * tam_elemento)
    return cache.fallos - antes
```

**Complejidad**

| Operación | Tiempo | Notas |
|---|---|---|
| `ensamblar` | O(líneas) | dos pasadas: etiquetas y validación |
| `CPU.ejecutar` | O(pasos) | acotado por `max_pasos` |
| `Cache.acceder` | O(vías) | con listas pequeñas; el hardware compara las vías en paralelo |
| `fallos_recorrido_matriz` | O(n²·vías) | n² accesos |


---

## Lab 3 — Procesos, memoria virtual y archivos

**Ideas clave**
- **Métricas:** *retorno* = fin − llegada; *espera* = retorno − duración; *respuesta* = primer inicio − llegada. FCFS sufre el **efecto convoy** (un proceso largo retrasa a todos); SJF/SRTF minimizan el retorno promedio pero pueden causar **inanición**; Round Robin da buena respuesta a costa de más cambios de contexto (el quantum es un compromiso).
- **SRTF decide cada unidad de tiempo:** se simula paso a paso y se fusionan los segmentos contiguos del mismo proceso. El desempate por llegada evita apropiaciones innecesarias entre iguales.
- **Round Robin:** los procesos que llegan justo cuando termina un quantum se encolan **antes** que el expulsado. Es una convención, pero hay que fijarla para que la salida sea determinista.
- **Páginas:** FIFO sufre la **anomalía de Belady** (más marcos → más fallos: 9 con 3 marcos, 10 con 4). LRU y el óptimo son algoritmos de pila y nunca empeoran. El óptimo (Belady) no es implementable en un kernel real (requiere conocer el futuro) pero es la cota para comparar.
- **MMU/TLB:** `dirección = (página, offset)` con `divmod`. La TLB es una caché de la tabla de páginas: un acierto evita el acceso a memoria extra. Al cambiar un mapeo hay que **invalidar** la entrada de la TLB (si no, usarías una traducción vieja) y en un *context switch* se vacía (o se etiqueta con ASID).
- **Dos niveles:** el directorio apunta a tablas que solo existen si se usan, por eso un espacio de 4 GiB no necesita 4 MiB de tabla por proceso.
- **Asignador:** *first fit* es rápido, *best fit* deja huecos diminutos, *worst fit* intenta dejar huecos grandes. `free` debe **fusionar** vecinos (coalescing) o la fragmentación externa crece sin límite.
- **MiniFS:** un inodo guarda tipo, tamaño y lista de bloques; el directorio es un mapa nombre→inodo. Sobrescribir libera primero los bloques viejos pero **solo si la nueva escritura cabe** (si no, el archivo original debe quedar intacto).

### Archivo: `lab03_procesos_memoria.py`
```python
"""Lab 3 · Sistema operativo: planificación, memoria virtual y archivos.

Cuatro piezas que el kernel implementa de verdad, simuladas en Python:

A. Planificadores de CPU (FCFS, SJF, SRTF, Round Robin) + métricas.
B. Reemplazo de páginas (FIFO, LRU, Óptimo) y la anomalía de Belady.
C. Traducción de direcciones: tabla de páginas, TLB y tabla de dos niveles.
D. Asignador de memoria dinámica (first/best/worst fit con coalescing)
   y un mini sistema de archivos con inodos y bloques.

Convenciones del planificador
-----------------------------
Un proceso es una tupla `(nombre, llegada, duracion)` con enteros ≥ 0
(duración > 0).  Los nombres son únicos.  Cada planificador devuelve un
**diagrama de Gantt**: lista de tuplas `(nombre, inicio, fin)` en orden de
tiempo.  Si un proceso ocupa la CPU de forma continua, es UN solo segmento
(fusiona los segmentos contiguos del mismo proceso).  Los huecos en que la CPU
está ociosa NO aparecen.

Ejecuta los tests con:
    python -m unittest test_lab03_procesos_memoria -v
"""
from collections import OrderedDict


# ==========================================================================
# A. Planificación de CPU
# ==========================================================================
def _fusionar(gantt):
    salida = []
    for nombre, ini, fin in gantt:
        if salida and salida[-1][0] == nombre and salida[-1][2] == ini:
            salida[-1] = (nombre, salida[-1][1], fin)
        else:
            salida.append((nombre, ini, fin))
    return salida


def fcfs(procesos):
    """First-Come First-Served (no apropiativo). Desempate: orden de la lista."""
    orden = sorted(range(len(procesos)), key=lambda i: (procesos[i][1], i))
    t, gantt = 0, []
    for i in orden:
        nombre, llegada, dur = procesos[i]
        ini = max(t, llegada)
        t = ini + dur
        gantt.append((nombre, ini, t))
    return gantt


def sjf(procesos):
    """Shortest Job First NO apropiativo.

    Cuando la CPU queda libre se elige, entre los ya llegados, el de menor
    duración; empate → menor llegada → menor posición en la lista.
    """
    pendientes = list(range(len(procesos)))
    t, gantt = 0, []
    while pendientes:
        listos = [i for i in pendientes if procesos[i][1] <= t]
        if not listos:
            t = min(procesos[i][1] for i in pendientes)
            continue
        i = min(listos, key=lambda k: (procesos[k][2], procesos[k][1], k))
        pendientes.remove(i)
        nombre, _, dur = procesos[i]
        gantt.append((nombre, t, t + dur))
        t += dur
    return gantt


def srtf(procesos):
    """Shortest Remaining Time First (SJF apropiativo), decidiendo en cada unidad de tiempo.

    En cada instante corre el proceso llegado con menor tiempo restante;
    empate → menor llegada → menor posición en la lista (así no hay
    apropiación innecesaria entre iguales).
    """
    resto = {i: p[2] for i, p in enumerate(procesos)}
    t, gantt = 0, []
    while resto:
        listos = [i for i in resto if procesos[i][1] <= t]
        if not listos:
            t = min(procesos[i][1] for i in resto)
            continue
        i = min(listos, key=lambda k: (resto[k], procesos[k][1], k))
        gantt.append((procesos[i][0], t, t + 1))
        resto[i] -= 1
        t += 1
        if resto[i] == 0:
            del resto[i]
    return _fusionar(gantt)


def round_robin(procesos, quantum):
    """Round Robin con `quantum` > 0 (ValueError si no).

    Regla de desempate: los procesos que llegan en el instante en que termina
    un quantum entran a la cola ANTES que el proceso que acaba de ser expulsado.
    """
    if quantum <= 0:
        raise ValueError("quantum debe ser > 0")
    orden = sorted(range(len(procesos)), key=lambda i: (procesos[i][1], i))
    resto = {i: procesos[i][2] for i in range(len(procesos))}
    cola, sig, t, gantt = [], 0, 0, []

    def admitir():
        nonlocal sig
        while sig < len(orden) and procesos[orden[sig]][1] <= t:
            cola.append(orden[sig])
            sig += 1

    admitir()
    while cola or sig < len(orden):
        if not cola:
            t = procesos[orden[sig]][1]
            admitir()
            continue
        i = cola.pop(0)
        corre = min(quantum, resto[i])
        gantt.append((procesos[i][0], t, t + corre))
        t += corre
        resto[i] -= corre
        admitir()
        if resto[i] > 0:
            cola.append(i)
    return _fusionar(gantt)


def metricas(procesos, gantt):
    """Devuelve `{nombre: {"retorno", "espera", "respuesta"}}`.

    retorno   = fin - llegada          (turnaround)
    espera    = retorno - duración     (tiempo en cola de listos)
    respuesta = primer inicio - llegada
    """
    info = {n: (ll, d) for n, ll, d in procesos}
    primero, ultimo = {}, {}
    for nombre, ini, fin in gantt:
        primero.setdefault(nombre, ini)
        ultimo[nombre] = fin
    res = {}
    for n, (ll, d) in info.items():
        retorno = ultimo[n] - ll
        res[n] = {"retorno": retorno, "espera": retorno - d, "respuesta": primero[n] - ll}
    return res


def promedios(m):
    """Promedia cada métrica de la salida de `metricas`. Devuelve dict con las mismas claves."""
    claves = ("retorno", "espera", "respuesta")
    return {k: sum(v[k] for v in m.values()) / len(m) for k in claves}


# ==========================================================================
# B. Reemplazo de páginas
# ==========================================================================
def _validar_marcos(marcos):
    if marcos <= 0:
        raise ValueError("marcos debe ser > 0")


def fallos_fifo(referencias, marcos):
    """Número de fallos de página con reemplazo FIFO."""
    _validar_marcos(marcos)
    cola, presentes, fallos = [], set(), 0
    for p in referencias:
        if p in presentes:
            continue
        fallos += 1
        if len(cola) == marcos:
            presentes.discard(cola.pop(0))
        cola.append(p)
        presentes.add(p)
    return fallos


def fallos_lru(referencias, marcos):
    """Número de fallos de página con reemplazo LRU (menos recientemente usada)."""
    _validar_marcos(marcos)
    cache, fallos = OrderedDict(), 0
    for p in referencias:
        if p in cache:
            cache.move_to_end(p)
            continue
        fallos += 1
        if len(cache) == marcos:
            cache.popitem(last=False)
        cache[p] = True
    return fallos


def fallos_optimo(referencias, marcos):
    """Número de fallos con el algoritmo ÓPTIMO de Belady (expulsa la página cuyo
    próximo uso está más lejos; si nunca se vuelve a usar, esa se expulsa primero)."""
    _validar_marcos(marcos)
    presentes, fallos = set(), 0
    for i, p in enumerate(referencias):
        if p in presentes:
            continue
        fallos += 1
        if len(presentes) == marcos:
            def proximo(q):
                try:
                    return referencias.index(q, i + 1)
                except ValueError:
                    return float("inf")
            presentes.discard(max(presentes, key=proximo))
        presentes.add(p)
    return fallos


# ==========================================================================
# C. Traducción de direcciones
# ==========================================================================
class FalloDePagina(Exception):
    """La página virtual no está presente. `args[0]` es el número de página virtual."""


class MMU:
    """Unidad de gestión de memoria con tabla de páginas de un nivel y TLB.

    * `MMU(tam_pagina, tabla, tlb_capacidad=4)`: `tabla` es un dict
      `{pagina_virtual: marco}` (se copia). La TLB es LRU.
    * `traducir(dv)` → dirección física `marco*tam_pagina + offset`.
      - `dv < 0` → ValueError.
      - Primero se mira la TLB (acierto → `tlb_hits += 1`).
      - Si falla (`tlb_misses += 1`) se consulta la tabla; si la página no
        está: `page_faults += 1` y se lanza `FalloDePagina(pagina)`.
        Si está, se inserta en la TLB (expulsando la LRU si está llena).
    * `mapear(pagina, marco)`: agrega/cambia la entrada e invalida la TLB de esa página.
    * `desmapear(pagina)`: la quita de la tabla y de la TLB (KeyError si no existía).
    * `vaciar_tlb()`: borra toda la TLB (lo que ocurre en un context switch).
    """

    def __init__(self, tam_pagina, tabla, tlb_capacidad=4):
        self.tam_pagina = tam_pagina
        self.tabla = dict(tabla)
        self.tlb_capacidad = tlb_capacidad
        self._tlb = OrderedDict()
        self.tlb_hits = 0
        self.tlb_misses = 0
        self.page_faults = 0

    def traducir(self, dv):
        if dv < 0:
            raise ValueError("dirección virtual negativa")
        pagina, offset = divmod(dv, self.tam_pagina)
        if pagina in self._tlb:
            self.tlb_hits += 1
            self._tlb.move_to_end(pagina)
            return self._tlb[pagina] * self.tam_pagina + offset
        self.tlb_misses += 1
        if pagina not in self.tabla:
            self.page_faults += 1
            raise FalloDePagina(pagina)
        if len(self._tlb) >= self.tlb_capacidad:
            self._tlb.popitem(last=False)
        self._tlb[pagina] = self.tabla[pagina]
        return self.tabla[pagina] * self.tam_pagina + offset

    def mapear(self, pagina, marco):
        self.tabla[pagina] = marco
        self._tlb.pop(pagina, None)

    def desmapear(self, pagina):
        del self.tabla[pagina]
        self._tlb.pop(pagina, None)

    def vaciar_tlb(self):
        self._tlb.clear()


def traducir_dos_niveles(dv, directorio, bits_l1, bits_l2, bits_offset):
    """Traducción con tabla de páginas de DOS niveles.

    `dv` se divide, de izquierda a derecha, en `bits_l1` bits (índice en el
    directorio), `bits_l2` bits (índice en la tabla de segundo nivel) y
    `bits_offset` bits.  `directorio` es `{i1: {i2: marco}}`.
    Devuelve la dirección física.  Si falta cualquier nivel lanza
    `FalloDePagina((i1, i2))`.  Si `dv` no cabe en los bits indicados o es
    negativo lanza ValueError.
    """
    if dv < 0 or dv >= 1 << (bits_l1 + bits_l2 + bits_offset):
        raise ValueError("dirección virtual fuera de rango")
    offset = dv & ((1 << bits_offset) - 1)
    i2 = (dv >> bits_offset) & ((1 << bits_l2) - 1)
    i1 = dv >> (bits_offset + bits_l2)
    try:
        marco = directorio[i1][i2]
    except KeyError:
        raise FalloDePagina((i1, i2)) from None
    return (marco << bits_offset) | offset


# ==========================================================================
# D. Asignador de memoria y mini sistema de archivos
# ==========================================================================
class Asignador:
    """Asignador de un heap de `tam` bytes con lista de huecos libres.

    * `malloc(n, estrategia="first")` → dirección inicial o `None` si no cabe.
      Estrategias: "first" (primer hueco por dirección que quepa), "best"
      (hueco más pequeño que quepa; empate → menor dirección), "worst"
      (hueco más grande; empate → menor dirección).  El bloque se toma del
      INICIO del hueco elegido.  `n <= 0` o estrategia inválida → ValueError.
    * `free(direccion)`: libera el bloque que empieza ahí y **fusiona** (coalescing)
      con los huecos vecinos.  Dirección que no es inicio de un bloque asignado
      (incluye doble free) → ValueError.
    * `libres()` → lista ordenada de `(inicio, tamaño)` de los huecos.
    * `usados()` → dict `{direccion: tamaño}` de bloques asignados.
    * `fragmentacion_externa()` → `1 - mayor_hueco / total_libre`
      (0.0 si no hay memoria libre).
    """

    def __init__(self, tam):
        self.tam = tam
        self._libres = [(0, tam)]
        self._usados = {}

    def malloc(self, n, estrategia="first"):
        if n <= 0:
            raise ValueError("n debe ser > 0")
        if estrategia not in ("first", "best", "worst"):
            raise ValueError("estrategia inválida")
        candidatos = [(ini, t) for ini, t in self._libres if t >= n]
        if not candidatos:
            return None
        if estrategia == "first":
            ini, t = candidatos[0]
        elif estrategia == "best":
            ini, t = min(candidatos, key=lambda h: (h[1], h[0]))
        else:
            ini, t = max(candidatos, key=lambda h: (h[1], -h[0]))
        self._libres.remove((ini, t))
        if t > n:
            self._libres.append((ini + n, t - n))
            self._libres.sort()
        self._usados[ini] = n
        return ini

    def free(self, direccion):
        if direccion not in self._usados:
            raise ValueError(f"{direccion} no es un bloque asignado")
        n = self._usados.pop(direccion)
        self._libres.append((direccion, n))
        self._libres.sort()
        fusion = [self._libres[0]]
        for ini, t in self._libres[1:]:
            pi, pt = fusion[-1]
            if pi + pt == ini:
                fusion[-1] = (pi, pt + t)
            else:
                fusion.append((ini, t))
        self._libres = fusion

    def libres(self):
        return list(self._libres)

    def usados(self):
        return dict(self._usados)

    def fragmentacion_externa(self):
        total = sum(t for _, t in self._libres)
        if total == 0:
            return 0.0
        return 1 - max(t for _, t in self._libres) / total


class MiniFS:
    """Sistema de archivos didáctico con inodos y bloques de tamaño fijo.

    `MiniFS(num_bloques=64, tam_bloque=16)`; las rutas son absolutas y usan
    `/` ("/", "/a", "/a/b.txt").  Existe el directorio raíz "/".

    * `mkdir(ruta)`: el padre debe existir y ser directorio
      (FileNotFoundError / NotADirectoryError); si ya existe → FileExistsError.
    * `escribir(ruta, datos: bytes)`: crea o SOBRESCRIBE un archivo, usando
      `ceil(len/tam_bloque)` bloques (0 bloques si está vacío) tomados del
      menor número libre.  Antes de asignar libera los bloques del contenido
      anterior.  Si no hay suficientes bloques → `OSError` y el contenido
      anterior queda intacto.  Sobre un directorio → IsADirectoryError.
    * `leer(ruta)` → bytes (FileNotFoundError / IsADirectoryError).
    * `listar(ruta)` → nombres ordenados de un directorio (NotADirectoryError si es archivo).
    * `borrar(ruta)`: archivo → libera sus bloques; directorio → solo si está vacío
      (OSError si no).  No se puede borrar "/" (OSError).
    * `stat(ruta)` → `{"tipo": "archivo"|"dir", "tam": bytes, "bloques": [números]}`.
    * `bloques_libres()` → cantidad de bloques sin usar.
    """

    def __init__(self, num_bloques=64, tam_bloque=16):
        self.tam_bloque = tam_bloque
        self._datos = [b""] * num_bloques
        self._libre = [True] * num_bloques
        self._inodos = {"/": {"tipo": "dir", "hijos": set()}}

    @staticmethod
    def _partes(ruta):
        if not ruta.startswith("/"):
            raise ValueError("la ruta debe ser absoluta")
        return [p for p in ruta.split("/") if p]

    def _padre_y_nombre(self, ruta):
        partes = self._partes(ruta)
        if not partes:
            raise OSError("operación inválida sobre la raíz")
        padre = "/" + "/".join(partes[:-1])
        if padre not in self._inodos:
            raise FileNotFoundError(padre)
        if self._inodos[padre]["tipo"] != "dir":
            raise NotADirectoryError(padre)
        return padre, partes[-1], "/" + "/".join(partes)

    def _norm(self, ruta):
        return "/" + "/".join(self._partes(ruta))

    def mkdir(self, ruta):
        padre, nombre, ruta = self._padre_y_nombre(ruta)
        if ruta in self._inodos:
            raise FileExistsError(ruta)
        self._inodos[ruta] = {"tipo": "dir", "hijos": set()}
        self._inodos[padre]["hijos"].add(nombre)

    def _liberar(self, bloques):
        for b in bloques:
            self._libre[b] = True
            self._datos[b] = b""

    def escribir(self, ruta, datos):
        padre, nombre, ruta = self._padre_y_nombre(ruta)
        previo = self._inodos.get(ruta)
        if previo and previo["tipo"] == "dir":
            raise IsADirectoryError(ruta)
        necesarios = -(-len(datos) // self.tam_bloque)
        disponibles = sum(self._libre) + (len(previo["bloques"]) if previo else 0)
        if necesarios > disponibles:
            raise OSError("sin espacio")
        if previo:
            self._liberar(previo["bloques"])
        elegidos = [i for i, l in enumerate(self._libre) if l][:necesarios]
        for k, b in enumerate(elegidos):
            self._libre[b] = False
            self._datos[b] = datos[k * self.tam_bloque:(k + 1) * self.tam_bloque]
        self._inodos[ruta] = {"tipo": "archivo", "tam": len(datos), "bloques": elegidos}
        self._inodos[padre]["hijos"].add(nombre)

    def _inodo(self, ruta):
        ruta = self._norm(ruta)
        if ruta not in self._inodos:
            raise FileNotFoundError(ruta)
        return ruta, self._inodos[ruta]

    def leer(self, ruta):
        _, ino = self._inodo(ruta)
        if ino["tipo"] == "dir":
            raise IsADirectoryError(ruta)
        return b"".join(self._datos[b] for b in ino["bloques"])

    def listar(self, ruta):
        _, ino = self._inodo(ruta)
        if ino["tipo"] != "dir":
            raise NotADirectoryError(ruta)
        return sorted(ino["hijos"])

    def borrar(self, ruta):
        padre, nombre, ruta = self._padre_y_nombre(ruta)
        if ruta not in self._inodos:
            raise FileNotFoundError(ruta)
        ino = self._inodos[ruta]
        if ino["tipo"] == "dir":
            if ino["hijos"]:
                raise OSError("directorio no vacío")
        else:
            self._liberar(ino["bloques"])
        del self._inodos[ruta]
        self._inodos[padre]["hijos"].discard(nombre)

    def stat(self, ruta):
        _, ino = self._inodo(ruta)
        if ino["tipo"] == "dir":
            return {"tipo": "dir", "tam": 0, "bloques": []}
        return {"tipo": "archivo", "tam": ino["tam"], "bloques": list(ino["bloques"])}

    def bloques_libres(self):
        return sum(self._libre)
```

**Complejidad**

| Función / clase | Tiempo | Espacio |
|---|---|---|
| `fcfs` | O(n log n) | O(n) |
| `sjf`, `round_robin` | O(n²) / O(n + T) | O(n) |
| `srtf` | O(T · n), T = tiempo total | O(n) |
| `fallos_fifo`, `fallos_lru` | O(r) (con estructuras adecuadas) | O(marcos) |
| `fallos_optimo` | O(r · marcos · r) ingenua | O(marcos) |
| `MMU.traducir` | O(1) | O(TLB + tabla) |
| `Asignador.malloc/free` | O(huecos) | O(bloques) |
| `MiniFS.escribir` | O(bloques) | O(bloques) |


---

## Lab 4 — Concurrencia

**Ideas clave**
- **Race condition:** `x += 1` son tres pasos (leer, sumar, escribir); si dos hilos se intercalan, se pierden incrementos. La exclusión mutua (`Lock`) hace que la sección crítica sea atómica. `actualizar(fn)` demuestra que la atomicidad debe cubrir TODO el leer-modificar-escribir.
- **Condition variable:** siempre se espera en un **bucle/predicado** (`wait_for`), nunca con un `if`, porque pueden ocurrir despertares espurios y porque otro hilo puede haber consumido la condición antes que tú. `notify_all` es la opción segura cuando distintos hilos esperan condiciones distintas (productores y consumidores en el mismo `Condition`).
- **Productor-consumidor:** el buffer acotado aplica *backpressure*: si los productores son más rápidos, se bloquean. `cerrar()` sustituye a la "píldora venenosa" y despierta a los consumidores dormidos.
- **Semáforo:** contador + condición. `with sem:` garantiza `liberar` aunque el cuerpo falle (si no, un error filtra permisos y el sistema se asfixia).
- **Lectores-escritores con preferencia de escritores:** si los lectores nuevos pasaran siempre, un flujo continuo de lectores dejaría a un escritor esperando para siempre (**inanición**). Contar `escritores_esperando` evita eso.
- **Pool + Futuro:** `Event` marca el resultado listo; guardar la excepción y relanzarla en `resultado()` evita perder errores en hilos. Los workers capturan `BaseException` para que una tarea mala no mate al worker.
- **Deadlock:** las 4 condiciones de Coffman (exclusión mutua, retener y esperar, no apropiación, espera circular). Se detecta buscando ciclos en el grafo de espera (cada nodo tiene a lo sumo una arista saliente → basta seguir la cadena, con un conjunto `visitado` para ser O(n)). Se **previene** rompiendo una condición: el orden global de adquisición elimina la espera circular (filósofos). El **algoritmo del banquero** *evita* el deadlock: solo concede peticiones si queda al menos una secuencia de finalización posible (estado seguro).

### Archivo: `lab04_concurrencia.py`
```python
"""Lab 4 · Concurrencia: construye las primitivas de sincronización.

Solo puedes usar de `threading`: `Thread`, `Lock`, `RLock`, `Condition` y
`Event`.  NO uses `threading.Semaphore`, `threading.Barrier`, `queue.Queue`
ni `concurrent.futures` (la idea es construirlos tú).

Los tests son concurrentes pero deterministas en su resultado: si tu código
tiene una condición de carrera o un deadlock, falla (o se cuelga: cada test
usa timeouts de seguridad para no bloquear la terminal).

Ejecuta los tests con:
    python -m unittest test_lab04_concurrencia -v
"""
import threading
from collections import deque
from contextlib import contextmanager


# --------------------------------------------------------------------------
# 1. Exclusión mutua
# --------------------------------------------------------------------------
class ContadorSeguro:
    """Contador compartido.

    * `incrementar(n=1)`: suma `n` de forma atómica; devuelve el valor nuevo.
    * `actualizar(fn)`: aplica ATÓMICAMENTE `valor = fn(valor)` (aunque `fn`
      tarde o ceda la CPU) y devuelve el valor nuevo.
    * `valor()`: lectura consistente.
    """

    def __init__(self, inicial=0):
        self._v = inicial
        self._lock = threading.Lock()

    def incrementar(self, n=1):
        with self._lock:
            self._v += n
            return self._v

    def actualizar(self, fn):
        with self._lock:
            self._v = fn(self._v)
            return self._v

    def valor(self):
        with self._lock:
            return self._v


# --------------------------------------------------------------------------
# 2. Productor-consumidor
# --------------------------------------------------------------------------
class BufferCerrado(Exception):
    """El buffer fue cerrado y ya no quedan elementos."""


class BufferAcotado:
    """Buffer FIFO de capacidad fija, seguro entre hilos.

    * `poner(x, timeout=None)`: bloquea mientras esté lleno. Si pasa `timeout`
      segundos sin lugar lanza `TimeoutError`. Si el buffer está cerrado lanza
      `RuntimeError`.
    * `sacar(timeout=None)`: bloquea mientras esté vacío (y abierto). Con
      `timeout` vencido lanza `TimeoutError`. Si está cerrado y vacío lanza
      `BufferCerrado`; si está cerrado pero quedan elementos, los entrega.
    * `cerrar()`: no se aceptan más `poner`; despierta a todos los bloqueados.
    * `len(buffer)`: elementos actuales (nunca > capacidad).
    * `capacidad <= 0` → ValueError.
    """

    def __init__(self, capacidad):
        if capacidad <= 0:
            raise ValueError("capacidad debe ser > 0")
        self.capacidad = capacidad
        self._items = deque()
        self._cerrado = False
        self._cond = threading.Condition()

    def __len__(self):
        with self._cond:
            return len(self._items)

    def poner(self, x, timeout=None):
        with self._cond:
            ok = self._cond.wait_for(lambda: self._cerrado or len(self._items) < self.capacidad, timeout)
            if self._cerrado:
                raise RuntimeError("buffer cerrado")
            if not ok:
                raise TimeoutError("buffer lleno")
            self._items.append(x)
            self._cond.notify_all()

    def sacar(self, timeout=None):
        with self._cond:
            self._cond.wait_for(lambda: self._items or self._cerrado, timeout)
            if self._items:
                x = self._items.popleft()
                self._cond.notify_all()
                return x
            if self._cerrado:
                raise BufferCerrado()
            raise TimeoutError("buffer vacío")

    def cerrar(self):
        with self._cond:
            self._cerrado = True
            self._cond.notify_all()


# --------------------------------------------------------------------------
# 3. Semáforo propio
# --------------------------------------------------------------------------
class Semaforo:
    """Semáforo contador construido con `Condition`.

    * `Semaforo(valor=1)`: valor < 0 → ValueError.
    * `adquirir(timeout=None)`: decrementa; bloquea si vale 0. Devuelve True,
      o False si `timeout` venció (sin consumir permiso).
    * `liberar()`: incrementa y despierta a un esperador.
    * Funciona como context manager (`with sem:`).
    """

    def __init__(self, valor=1):
        if valor < 0:
            raise ValueError("valor inicial < 0")
        self._valor = valor
        self._cond = threading.Condition()

    def adquirir(self, timeout=None):
        with self._cond:
            if not self._cond.wait_for(lambda: self._valor > 0, timeout):
                return False
            self._valor -= 1
            return True

    def liberar(self):
        with self._cond:
            self._valor += 1
            self._cond.notify()

    def __enter__(self):
        self.adquirir()
        return self

    def __exit__(self, *exc):
        self.liberar()
        return False


# --------------------------------------------------------------------------
# 4. Lectores-escritores
# --------------------------------------------------------------------------
class LectoresEscritores:
    """Lock de lectura/escritura con PREFERENCIA DE ESCRITORES.

    * Varios lectores pueden estar dentro a la vez; un escritor está solo.
    * Si hay un escritor esperando, los lectores NUEVOS deben esperar
      (evita que los escritores mueran de inanición).
    * API: `adquirir_lectura()`, `liberar_lectura()`, `adquirir_escritura()`,
      `liberar_escritura()` y los context managers `lectura()` / `escritura()`.
    """

    def __init__(self):
        self._cond = threading.Condition()
        self._lectores = 0
        self._escribiendo = False
        self._escritores_esperando = 0

    def adquirir_lectura(self):
        with self._cond:
            self._cond.wait_for(lambda: not self._escribiendo and self._escritores_esperando == 0)
            self._lectores += 1

    def liberar_lectura(self):
        with self._cond:
            self._lectores -= 1
            if self._lectores == 0:
                self._cond.notify_all()

    def adquirir_escritura(self):
        with self._cond:
            self._escritores_esperando += 1
            try:
                self._cond.wait_for(lambda: not self._escribiendo and self._lectores == 0)
            finally:
                self._escritores_esperando -= 1
            self._escribiendo = True

    def liberar_escritura(self):
        with self._cond:
            self._escribiendo = False
            self._cond.notify_all()

    @contextmanager
    def lectura(self):
        self.adquirir_lectura()
        try:
            yield
        finally:
            self.liberar_lectura()

    @contextmanager
    def escritura(self):
        self.adquirir_escritura()
        try:
            yield
        finally:
            self.liberar_escritura()


# --------------------------------------------------------------------------
# 5. Pool de hilos
# --------------------------------------------------------------------------
class Futuro:
    """Resultado diferido de una tarea.

    * `resultado(timeout=None)`: bloquea hasta que la tarea termine; devuelve su
      valor o RE-LANZA la excepción que ella lanzó. `TimeoutError` si vence.
    * `listo()`: True si ya terminó.
    * Internamente los workers llaman a `_fijar(valor=..., error=...)`.
    """

    def __init__(self):
        self._evento = threading.Event()
        self._valor = None
        self._error = None

    def _fijar(self, valor=None, error=None):
        self._valor, self._error = valor, error
        self._evento.set()

    def listo(self):
        return self._evento.is_set()

    def resultado(self, timeout=None):
        if not self._evento.wait(timeout):
            raise TimeoutError("la tarea no terminó a tiempo")
        if self._error is not None:
            raise self._error
        return self._valor


class PoolHilos:
    """Pool fijo de `n` hilos trabajadores con cola de tareas.

    * `enviar(fn, *args, **kwargs)` → `Futuro` (RuntimeError si el pool está cerrado).
    * Una tarea que lanza excepción NO mata al worker: la excepción va al Futuro.
    * `cerrar(esperar=True)`: no acepta más tareas; ejecuta las ya encoladas y
      termina los workers (si `esperar`, hace `join`). Idempotente.
    * Es context manager (`with PoolHilos(4) as pool:` cierra al salir).
    * `n <= 0` → ValueError.
    """

    def __init__(self, n):
        if n <= 0:
            raise ValueError("n debe ser > 0")
        self._tareas = deque()
        self._cond = threading.Condition()
        self._cerrado = False
        self._hilos = [threading.Thread(target=self._trabajar, daemon=True) for _ in range(n)]
        for h in self._hilos:
            h.start()

    def _trabajar(self):
        while True:
            with self._cond:
                self._cond.wait_for(lambda: self._tareas or self._cerrado)
                if not self._tareas:
                    return
                fn, args, kwargs, fut = self._tareas.popleft()
            try:
                fut._fijar(valor=fn(*args, **kwargs))
            except BaseException as e:      # noqa: BLE001 - se reenvía al Futuro
                fut._fijar(error=e)

    def enviar(self, fn, *args, **kwargs):
        fut = Futuro()
        with self._cond:
            if self._cerrado:
                raise RuntimeError("pool cerrado")
            self._tareas.append((fn, args, kwargs, fut))
            self._cond.notify()
        return fut

    def cerrar(self, esperar=True):
        with self._cond:
            self._cerrado = True
            self._cond.notify_all()
        if esperar:
            for h in self._hilos:
                h.join()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()
        return False


# --------------------------------------------------------------------------
# 6. Deadlock: detección, evitación y filósofos
# --------------------------------------------------------------------------
def detectar_deadlock(posee, espera):
    """Detecta deadlock con el grafo de espera (wait-for graph).

    `posee`: `{recurso: proceso_que_lo_tiene}`; `espera`: `{proceso: recurso_que_pide}`.
    El proceso P espera a Q si P pide un recurso que tiene Q.  Devuelve la lista
    ORDENADA de todos los procesos que forman parte de algún ciclo
    (incluye el caso P pide un recurso que ya tiene P), o `[]` si no hay deadlock.
    Debe correr en tiempo lineal (cadenas de 20 000 procesos).
    """
    sig = {}
    for p, r in espera.items():
        if r in posee:
            sig[p] = posee[r]
    en_ciclo = set()
    visitado = set()
    for inicio in sig:
        if inicio in visitado:
            continue
        camino, indice, actual = [], {}, inicio
        while actual in sig and actual not in visitado:
            indice[actual] = len(camino)
            camino.append(actual)
            visitado.add(actual)
            actual = sig[actual]
        if actual in indice:
            en_ciclo.update(camino[indice[actual]:])
    return sorted(en_ciclo)


def secuencia_segura(disponible, maximo, asignado):
    """Algoritmo del banquero (comprobación de estado seguro).

    `disponible`: lista con las unidades libres de cada tipo de recurso;
    `maximo[i]` y `asignado[i]`: listas por proceso.  Necesidad = máximo - asignado.
    En cada paso se elige el proceso NO terminado de MENOR ÍNDICE cuya necesidad
    cabe en lo disponible; al terminar devuelve sus recursos.  Devuelve la lista
    de índices en orden de finalización, o `None` si el estado es inseguro.
    No modifica sus argumentos.
    """
    n = len(maximo)
    trabajo = list(disponible)
    hecho = [False] * n
    orden = []
    while len(orden) < n:
        for i in range(n):
            if not hecho[i] and all(m - a <= w for m, a, w in zip(maximo[i], asignado[i], trabajo)):
                hecho[i] = True
                orden.append(i)
                trabajo = [w + a for w, a in zip(trabajo, asignado[i])]
                break
        else:
            return None
    return orden


def filosofos(n, comidas, al_comer=None, timeout=20):
    """Problema de los filósofos comensales SIN deadlock.

    Lanza `n` hilos; el filósofo `i` usa los tenedores `i` y `(i+1) % n` y come
    `comidas` veces.  Cada vez que tiene ambos tenedores llama a `al_comer(i)`
    (si se dio) y luego los suelta.  Evita el deadlock imponiendo un ORDEN
    GLOBAL de adquisición de los tenedores (siempre primero el de menor número).
    Devuelve la lista con cuántas veces comió cada filósofo.  Si los hilos no
    terminan en `timeout` segundos lanza `TimeoutError`.  `n < 2` → ValueError.
    """
    if n < 2:
        raise ValueError("se necesitan al menos 2 filósofos")
    tenedores = [threading.Lock() for _ in range(n)]
    contador = [0] * n

    def vivir(i):
        a, b = sorted((i, (i + 1) % n))
        for _ in range(comidas):
            with tenedores[a], tenedores[b]:
                if al_comer:
                    al_comer(i)
                contador[i] += 1

    hilos = [threading.Thread(target=vivir, args=(i,), daemon=True) for i in range(n)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout)
    if any(h.is_alive() for h in hilos):
        raise TimeoutError("posible deadlock")
    return contador
```

**Complejidad**

| Primitiva | Tiempo por operación | Notas |
|---|---|---|
| `ContadorSeguro` | O(1) | contención con muchos hilos |
| `BufferAcotado.poner/sacar` | O(1) | bloquea, no consume CPU |
| `Semaforo`, `LectoresEscritores` | O(1) | `notify_all` despierta a todos (coste O(esperando)) |
| `PoolHilos.enviar` | O(1) | n hilos fijos |
| `detectar_deadlock` | O(P + R) | cada proceso se visita una vez |
| `secuencia_segura` | O(P² · R) | P procesos, R tipos de recurso |
| `filosofos` | O(n · comidas) | sin deadlock gracias al orden |


---

## Lab 5 — Redes: IP, checksum, HTTP, DNS y TCP

**Ideas clave**
- **IPv4 y CIDR:** una IP es un entero de 32 bits. `mascara(p)` = `p` unos seguidos de ceros; `red = ip & mascara`; `broadcast = red | ~mascara`. Hosts utilizables = 2^(32−p) − 2 (salvo /31 por RFC 3021 y /32). La **coincidencia por prefijo más largo** es cómo un router elige entre `0.0.0.0/0` y rutas más específicas.
- **Checksum de Internet:** suma de palabras de 16 bits con *end-around carry* y complemento a uno. Verificar = sumar todo (datos + checksum) y obtener `0xFFFF` (o `0` tras complementar). Detecta cualquier error de un solo bit, pero NO errores que se compensan (por eso TCP/TLS añaden más capas: CRC en enlace, MAC en TLS).
- **HTTP:** es texto con estructura estricta: línea de petición, cabeceras `Nombre: valor`, línea vacía (CRLF CRLF), cuerpo. El `Content-Length` dice cuántos bytes leer; sin él no hay forma de delimitar el cuerpo. Un parser robusto **rechaza** lo ambiguo (espacios antes de `:`, ausencia de `Host`) porque esas ambigüedades son la base del *request smuggling*.
- **DNS:** nombres como secuencia de etiquetas con prefijo de longitud; la **compresión** usa punteros de 14 bits (`0xC0 | offset`) a nombres anteriores. Al decodificar hay que limitar los saltos (un puntero malicioso a sí mismo causaría un bucle infinito) y respetar que el offset siguiente es el del lugar *original*, no el del salto.
- **Máquina de estados TCP:** el *three-way handshake* acuerda números de secuencia; el cierre activo termina en `TIME_WAIT` (2·MSL) para absorber segmentos retrasados y evitar confundirlos con una conexión nueva. El cierre pasivo pasa por `CLOSE_WAIT` → `LAST_ACK`.
- **Ventanas deslizantes:** Go-Back-N retransmite toda la ventana tras una pérdida (receptor simple, desperdicia ancho de banda); Selective Repeat retransmite solo lo perdido (receptor con buffer). Con ventana 1 ambos son *stop-and-wait*.
- **Congestión (Tahoe):** *slow start* duplica `cwnd` por RTT hasta `ssthresh`; luego *congestion avoidance* suma 1 por RTT (AIMD); una pérdida reduce `ssthresh` a la mitad y reinicia `cwnd`. La forma de "sierra" es la firma de TCP.

### Archivo: `lab05_redes.py`
```python
"""Lab 5 · Redes: direccionamiento IP, checksum, HTTP, DNS y TCP.

Todo se hace sobre bytes y enteros (sin abrir sockets): así los tests son
deterministas y puedes depurar cada protocolo con un `print`.

Puedes usar `struct`, `ipaddress` solo para `AAAA` (en DNS) y `urllib.parse`
para la query-string.  El resto (IPv4, CIDR, checksum, parser HTTP, DNS) debes
escribirlo tú.

Ejecuta los tests con:
    python -m unittest test_lab05_redes -v
"""
import ipaddress
import struct
from dataclasses import dataclass, field
from urllib.parse import parse_qsl


# ==========================================================================
# 1. Direccionamiento IPv4 y CIDR
# ==========================================================================
def ip_a_int(ip):
    """'192.168.1.10' → 3232235786. ValueError si no son 4 octetos decimales 0-255
    (se rechazan ceros a la izquierda como '01', espacios y signos)."""
    partes = ip.split(".")
    if len(partes) != 4:
        raise ValueError(f"IP inválida: {ip!r}")
    n = 0
    for p in partes:
        if not (p.isascii() and p.isdigit()) or (len(p) > 1 and p[0] == "0") or int(p) > 255:
            raise ValueError(f"IP inválida: {ip!r}")
        n = n * 256 + int(p)
    return n


def int_a_ip(n):
    """Inversa de `ip_a_int`. ValueError si n no está en [0, 2**32 - 1]."""
    if not 0 <= n < 2 ** 32:
        raise ValueError("fuera de rango")
    return ".".join(str((n >> s) & 255) for s in (24, 16, 8, 0))


def mascara(prefijo):
    """Máscara de red como entero: mascara(24) == 0xFFFFFF00. ValueError si prefijo ∉ [0, 32]."""
    if not 0 <= prefijo <= 32:
        raise ValueError("prefijo inválido")
    return (0xFFFFFFFF << (32 - prefijo)) & 0xFFFFFFFF


def parsear_cidr(cidr):
    """'10.1.2.3/8' → (entero_de_la_ip, 8) SIN aplicar la máscara. ValueError si es inválido."""
    if cidr.count("/") != 1:
        raise ValueError("CIDR inválido")
    ip, pref = cidr.split("/")
    if not (pref.isascii() and pref.isdigit()):
        raise ValueError("prefijo inválido")
    prefijo = int(pref)
    mascara(prefijo)
    return ip_a_int(ip), prefijo


def info_subred(cidr):
    """Devuelve un dict con (todas cadenas, salvo `hosts`, que es int):

    `red`, `broadcast`, `mascara`, `primera`, `ultima`, `hosts` (utilizables).
    Casos especiales: /32 → un solo host (primera = ultima = red);
    /31 → 2 hosts (RFC 3021: primera = red, ultima = broadcast).
    Se normaliza: '192.168.1.77/24' tiene red 192.168.1.0.
    """
    ip, p = parsear_cidr(cidr)
    m = mascara(p)
    red = ip & m
    bc = red | (~m & 0xFFFFFFFF)
    if p == 32:
        prim = ult = red
        hosts = 1
    elif p == 31:
        prim, ult, hosts = red, bc, 2
    else:
        prim, ult, hosts = red + 1, bc - 1, 2 ** (32 - p) - 2
    return {"red": int_a_ip(red), "broadcast": int_a_ip(bc), "mascara": int_a_ip(m),
            "primera": int_a_ip(prim), "ultima": int_a_ip(ult), "hosts": hosts}


def ip_en_cidr(ip, cidr):
    """True si `ip` pertenece a la red `cidr`."""
    base, p = parsear_cidr(cidr)
    m = mascara(p)
    return ip_a_int(ip) & m == base & m


def subdividir(cidr, nuevo_prefijo):
    """Divide la red en subredes de `nuevo_prefijo`; devuelve lista ordenada de 'a.b.c.d/p'.

    ValueError si nuevo_prefijo < prefijo original o > 32.
    """
    base, p = parsear_cidr(cidr)
    if not p <= nuevo_prefijo <= 32:
        raise ValueError("nuevo prefijo inválido")
    red = base & mascara(p)
    paso = 1 << (32 - nuevo_prefijo)
    return [f"{int_a_ip(red + k * paso)}/{nuevo_prefijo}" for k in range(1 << (nuevo_prefijo - p))]


def es_privada(ip):
    """True para 10.0.0.0/8, 172.16.0.0/12 y 192.168.0.0/16 (RFC 1918)."""
    return any(ip_en_cidr(ip, c) for c in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def ruta_mas_especifica(tabla, ip):
    """Longest-prefix match. `tabla` es una lista de `(cidr, destino)`.

    Devuelve el destino de la entrada que contiene `ip` con el PREFIJO MÁS LARGO,
    o `None` si ninguna coincide.  La ruta por defecto es '0.0.0.0/0'.
    """
    mejor, mejor_p = None, -1
    for cidr, destino in tabla:
        if ip_en_cidr(ip, cidr):
            p = parsear_cidr(cidr)[1]
            if p > mejor_p:
                mejor, mejor_p = destino, p
    return mejor


# ==========================================================================
# 2. Checksum de Internet (RFC 1071)
# ==========================================================================
def checksum_internet(datos):
    """Complemento a uno de la suma de palabras de 16 bits (big-endian).

    Si la longitud es impar se rellena con un byte 0 al final.  Los acarreos
    que desbordan 16 bits se suman de vuelta (end-around carry).  Ejemplo RFC:
    bytes 00 01 f2 03 f4 f5 f6 f7 → 0x220d.
    """
    if len(datos) % 2:
        datos += b"\x00"
    total = 0
    for (palabra,) in struct.iter_unpack("!H", datos):
        total += palabra
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def verificar_checksum(datos, checksum):
    """True si `checksum` es correcto para `datos` (relleno con 0 si la longitud es impar,
    y luego se agregan los 2 bytes del checksum; el resultado debe ser 0)."""
    if len(datos) % 2:
        datos += b"\x00"
    return checksum_internet(datos + checksum.to_bytes(2, "big")) == 0


# ==========================================================================
# 3. HTTP/1.1
# ==========================================================================
class ErrorHTTP(Exception):
    """Petición mal formada. `args[0]` = código HTTP sugerido (400, 505...), `args[1]` = mensaje."""


@dataclass
class Peticion:
    metodo: str
    ruta: str                 # sin query-string
    version: str              # 'HTTP/1.0' o 'HTTP/1.1'
    cabeceras: dict = field(default_factory=dict)   # claves en minúsculas
    cuerpo: bytes = b""
    query: dict = field(default_factory=dict)       # parámetros decodificados


FRASES = {200: "OK", 201: "Created", 204: "No Content", 301: "Moved Permanently",
          302: "Found", 304: "Not Modified", 400: "Bad Request", 403: "Forbidden",
          404: "Not Found", 405: "Method Not Allowed", 500: "Internal Server Error",
          505: "HTTP Version Not Supported"}


def parsear_peticion(datos):
    """Convierte los bytes de una petición HTTP en una `Peticion`.

    Reglas (todo incumplimiento → `ErrorHTTP(400, msg)`, salvo la versión):
      * La cabecera termina en CRLF CRLF; las líneas se separan con CRLF.
      * Línea de petición: exactamente 3 campos 'MÉTODO RUTA VERSIÓN'. MÉTODO en
        mayúsculas ASCII; RUTA empieza con '/'. VERSIÓN 'HTTP/1.0' o 'HTTP/1.1'
        (otra del estilo 'HTTP/x.y' → `ErrorHTTP(505, ...)`; cualquier otra cosa → 400).
      * Cada cabecera es 'Nombre: valor' (nombre sin espacios, no vacío); el nombre se
        guarda en minúsculas y el valor sin espacios en los extremos. Si se repite se
        unen con ', '.
      * HTTP/1.1 exige cabecera Host.
      * Con Content-Length (entero ≥ 0, si no → 400) el cuerpo son EXACTAMENTE esos
        bytes tras la cabecera; si faltan bytes → 400. Sin Content-Length el cuerpo es b"".
      * La query-string ('/ruta?a=1&b=2') se separa de `ruta` y se decodifica en `query`
        (con porcentajes y '+', conservando valores vacíos; ante claves repetidas gana la última).
    """
    corte = datos.find(b"\r\n\r\n")
    if corte < 0:
        raise ErrorHTTP(400, "cabecera incompleta")
    try:
        cabecera = datos[:corte].decode("ascii")
    except UnicodeDecodeError:
        raise ErrorHTTP(400, "cabecera no ASCII") from None
    lineas = cabecera.split("\r\n")
    partes = lineas[0].split(" ")
    if len(partes) != 3 or not all(partes):
        raise ErrorHTTP(400, "línea de petición inválida")
    metodo, objetivo, version = partes
    if not (metodo.isascii() and metodo.isalpha() and metodo.isupper()):
        raise ErrorHTTP(400, "método inválido")
    if not objetivo.startswith("/"):
        raise ErrorHTTP(400, "ruta inválida")
    if version not in ("HTTP/1.0", "HTTP/1.1"):
        if version.startswith("HTTP/") and version[5:6].isdigit():
            raise ErrorHTTP(505, "versión no soportada")
        raise ErrorHTTP(400, "versión inválida")
    cabeceras = {}
    for linea in lineas[1:]:
        nombre, sep, valor = linea.partition(":")
        if not sep or not nombre or nombre != nombre.strip() or " " in nombre:
            raise ErrorHTTP(400, f"cabecera inválida: {linea!r}")
        nombre = nombre.lower()
        valor = valor.strip()
        cabeceras[nombre] = f"{cabeceras[nombre]}, {valor}" if nombre in cabeceras else valor
    if version == "HTTP/1.1" and "host" not in cabeceras:
        raise ErrorHTTP(400, "falta Host")
    resto = datos[corte + 4:]
    cuerpo = b""
    if "content-length" in cabeceras:
        cl = cabeceras["content-length"]
        if not (cl.isascii() and cl.isdigit()):
            raise ErrorHTTP(400, "Content-Length inválido")
        n = int(cl)
        if len(resto) < n:
            raise ErrorHTTP(400, "cuerpo incompleto")
        cuerpo = resto[:n]
    ruta, _, qs = objetivo.partition("?")
    query = dict(parse_qsl(qs, keep_blank_values=True))
    return Peticion(metodo, ruta, version, cabeceras, cuerpo, query)


def construir_respuesta(codigo, cuerpo=b"", cabeceras=None):
    """Construye los bytes de una respuesta HTTP/1.1.

    * Línea de estado 'HTTP/1.1 <código> <frase>' (usa `FRASES`; código fuera de
      100..599 → ValueError; si no está en `FRASES` la frase es 'Unknown').
    * `cuerpo` debe ser `bytes` (si no, TypeError).
    * Las cabeceras de `cabeceras` (dict) van primero y en orden. Se añade
      `Content-Length` con el largo del cuerpo y `Connection: close` si el
      llamador no los dio (la comparación de nombres no distingue mayúsculas).
    * Para 204 y 304 no se envía cuerpo ni Content-Length.
    * Todas las líneas terminan en CRLF y hay una línea vacía antes del cuerpo.
    """
    if not 100 <= codigo <= 599:
        raise ValueError("código inválido")
    if not isinstance(cuerpo, (bytes, bytearray)):
        raise TypeError("el cuerpo debe ser bytes")
    cab = dict(cabeceras or {})
    presentes = {k.lower() for k in cab}
    sin_cuerpo = codigo in (204, 304)
    if sin_cuerpo:
        cuerpo = b""
    elif "content-length" not in presentes:
        cab["Content-Length"] = str(len(cuerpo))
    if "connection" not in presentes:
        cab["Connection"] = "close"
    cabecera = f"HTTP/1.1 {codigo} {FRASES.get(codigo, 'Unknown')}\r\n"
    cabecera += "".join(f"{k}: {v}\r\n" for k, v in cab.items()) + "\r\n"
    return cabecera.encode("ascii") + bytes(cuerpo)


def tipo_mime(ruta):
    """Content-Type según la extensión (sin distinguir mayúsculas).

    html → 'text/html; charset=utf-8'; css → 'text/css; charset=utf-8';
    js → 'text/javascript; charset=utf-8'; txt → 'text/plain; charset=utf-8';
    json → 'application/json'; png → 'image/png'; jpg/jpeg → 'image/jpeg';
    gif → 'image/gif'; svg → 'image/svg+xml'; ico → 'image/x-icon';
    pdf → 'application/pdf'; cualquier otra (o sin extensión) → 'application/octet-stream'.
    """
    tipos = {
        "html": "text/html; charset=utf-8", "css": "text/css; charset=utf-8",
        "js": "text/javascript; charset=utf-8", "txt": "text/plain; charset=utf-8",
        "json": "application/json", "png": "image/png", "jpg": "image/jpeg",
        "jpeg": "image/jpeg", "gif": "image/gif", "svg": "image/svg+xml",
        "ico": "image/x-icon", "pdf": "application/pdf",
    }
    nombre = ruta.rsplit("/", 1)[-1]
    if "." not in nombre:
        return "application/octet-stream"
    return tipos.get(nombre.rsplit(".", 1)[1].lower(), "application/octet-stream")


# ==========================================================================
# 4. DNS (RFC 1035)
# ==========================================================================
def codificar_nombre(nombre):
    """'www.ejemplo.com' → b'\\x03www\\x07ejemplo\\x03com\\x00'.

    Admite un punto final ('a.com.'); '' y '.' codifican la raíz (b'\\x00').
    ValueError si una etiqueta está vacía ('a..b') o mide > 63 bytes, o si
    el nombre codificado excede 255 bytes.
    """
    if nombre in ("", "."):
        return b"\x00"
    if nombre.endswith("."):
        nombre = nombre[:-1]
    salida = b""
    for etiqueta in nombre.split("."):
        datos = etiqueta.encode("ascii")
        if not datos or len(datos) > 63:
            raise ValueError("etiqueta inválida")
        salida += bytes([len(datos)]) + datos
    salida += b"\x00"
    if len(salida) > 255:
        raise ValueError("nombre demasiado largo")
    return salida


def decodificar_nombre(datos, offset):
    """Lee un nombre en `datos` desde `offset`, soportando COMPRESIÓN (punteros 0xC0).

    Devuelve `(nombre, offset_siguiente)` donde `offset_siguiente` es el byte
    justo después del nombre EN EL LUGAR ORIGINAL (si hubo puntero, justo
    después de sus 2 bytes). El nombre no lleva punto final ('' para la raíz).
    ValueError si el mensaje está truncado o los punteros forman un ciclo.
    """
    etiquetas, siguiente, saltos = [], None, 0
    pos = offset
    while True:
        if pos >= len(datos):
            raise ValueError("mensaje truncado")
        largo = datos[pos]
        if largo & 0xC0 == 0xC0:
            if pos + 1 >= len(datos):
                raise ValueError("puntero truncado")
            if siguiente is None:
                siguiente = pos + 2
            pos = ((largo & 0x3F) << 8) | datos[pos + 1]
            saltos += 1
            if saltos > 50:
                raise ValueError("ciclo de punteros")
            continue
        if largo == 0:
            if siguiente is None:
                siguiente = pos + 1
            return ".".join(etiquetas), siguiente
        if largo & 0xC0 or pos + 1 + largo > len(datos):
            raise ValueError("etiqueta inválida o truncada")
        etiquetas.append(datos[pos + 1:pos + 1 + largo].decode("ascii"))
        pos += 1 + largo


def construir_consulta(nombre, id_, tipo=1):
    """Mensaje DNS de consulta con 1 pregunta.

    Cabecera de 12 bytes (`!HHHHHH`): id, flags=0x0100 (RD=1), QDCOUNT=1 y
    ANCOUNT=NSCOUNT=ARCOUNT=0.  Pregunta: nombre codificado + QTYPE (`tipo`) + QCLASS=1 (IN).
    """
    return struct.pack("!HHHHHH", id_, 0x0100, 1, 0, 0, 0) + codificar_nombre(nombre) + struct.pack("!HH", tipo, 1)


def parsear_respuesta(datos):
    """Interpreta una respuesta DNS.

    Devuelve `{"id": int, "rcode": int, "respuestas": [ {...}, ... ]}`.
    Cada respuesta es `{"nombre", "tipo", "ttl", "dato"}` donde `dato` es:
      A (1) → 'a.b.c.d'; AAAA (28) → texto IPv6 (usa `ipaddress`);
      CNAME (5) → nombre (¡puede usar punteros dentro del RDATA!); otro tipo → los bytes crudos.
    Se saltan las preguntas (QDCOUNT).  ValueError si: el mensaje mide < 12 bytes,
    el bit QR no indica respuesta, o algo está truncado.
    """
    if len(datos) < 12:
        raise ValueError("mensaje demasiado corto")
    id_, flags, qd, an, _, _ = struct.unpack("!HHHHHH", datos[:12])
    if not flags & 0x8000:
        raise ValueError("no es una respuesta")
    pos = 12
    for _ in range(qd):
        _, pos = decodificar_nombre(datos, pos)
        pos += 4
    respuestas = []
    for _ in range(an):
        nombre, pos = decodificar_nombre(datos, pos)
        if pos + 10 > len(datos):
            raise ValueError("registro truncado")
        tipo, _clase, ttl, rdlen = struct.unpack("!HHIH", datos[pos:pos + 10])
        pos += 10
        if pos + rdlen > len(datos):
            raise ValueError("RDATA truncado")
        rdata = datos[pos:pos + rdlen]
        if tipo == 1 and rdlen == 4:
            dato = ".".join(str(b) for b in rdata)
        elif tipo == 28 and rdlen == 16:
            dato = str(ipaddress.IPv6Address(rdata))
        elif tipo == 5:
            dato, _ = decodificar_nombre(datos, pos)
        else:
            dato = bytes(rdata)
        pos += rdlen
        respuestas.append({"nombre": nombre, "tipo": tipo, "ttl": ttl, "dato": dato})
    return {"id": id_, "rcode": flags & 0xF, "respuestas": respuestas}


# ==========================================================================
# 5. TCP: máquina de estados, ventanas y congestión
# ==========================================================================
def transicion(estado, evento):
    """Una transición de la máquina de estados de TCP (RFC 793, simplificada).

    Devuelve `(nuevo_estado, segmento_enviado_o_None)`. Estados: CLOSED, LISTEN,
    SYN_SENT, SYN_RCVD, ESTABLISHED, FIN_WAIT_1, FIN_WAIT_2, CLOSE_WAIT, CLOSING,
    LAST_ACK, TIME_WAIT.  Eventos y transiciones:

      CLOSED      abrir_pasivo→LISTEN · abrir_activo→SYN_SENT (envía SYN)
      LISTEN      recv_SYN→SYN_RCVD (SYN+ACK) · cerrar→CLOSED
      SYN_SENT    recv_SYN+ACK→ESTABLISHED (ACK) · recv_SYN→SYN_RCVD (SYN+ACK) ·
                  cerrar→CLOSED · timeout→CLOSED
      SYN_RCVD    recv_ACK→ESTABLISHED · cerrar→FIN_WAIT_1 (FIN) · recv_RST→LISTEN
      ESTABLISHED cerrar→FIN_WAIT_1 (FIN) · recv_FIN→CLOSE_WAIT (ACK)
      FIN_WAIT_1  recv_ACK→FIN_WAIT_2 · recv_FIN→CLOSING (ACK) · recv_FIN+ACK→TIME_WAIT (ACK)
      FIN_WAIT_2  recv_FIN→TIME_WAIT (ACK)
      CLOSE_WAIT  cerrar→LAST_ACK (FIN)
      CLOSING     recv_ACK→TIME_WAIT
      LAST_ACK    recv_ACK→CLOSED
      TIME_WAIT   timeout→CLOSED
      (recv_RST → CLOSED en SYN_SENT, ESTABLISHED, FIN_WAIT_1/2, CLOSE_WAIT, CLOSING, LAST_ACK)
    Cualquier otra combinación → ValueError.
    """
    tabla = {
        ("CLOSED", "abrir_pasivo"): ("LISTEN", None),
        ("CLOSED", "abrir_activo"): ("SYN_SENT", "SYN"),
        ("LISTEN", "recv_SYN"): ("SYN_RCVD", "SYN+ACK"),
        ("LISTEN", "cerrar"): ("CLOSED", None),
        ("SYN_SENT", "recv_SYN+ACK"): ("ESTABLISHED", "ACK"),
        ("SYN_SENT", "recv_SYN"): ("SYN_RCVD", "SYN+ACK"),
        ("SYN_SENT", "cerrar"): ("CLOSED", None),
        ("SYN_SENT", "timeout"): ("CLOSED", None),
        ("SYN_RCVD", "recv_ACK"): ("ESTABLISHED", None),
        ("SYN_RCVD", "cerrar"): ("FIN_WAIT_1", "FIN"),
        ("SYN_RCVD", "recv_RST"): ("LISTEN", None),
        ("ESTABLISHED", "cerrar"): ("FIN_WAIT_1", "FIN"),
        ("ESTABLISHED", "recv_FIN"): ("CLOSE_WAIT", "ACK"),
        ("FIN_WAIT_1", "recv_ACK"): ("FIN_WAIT_2", None),
        ("FIN_WAIT_1", "recv_FIN"): ("CLOSING", "ACK"),
        ("FIN_WAIT_1", "recv_FIN+ACK"): ("TIME_WAIT", "ACK"),
        ("FIN_WAIT_2", "recv_FIN"): ("TIME_WAIT", "ACK"),
        ("CLOSE_WAIT", "cerrar"): ("LAST_ACK", "FIN"),
        ("CLOSING", "recv_ACK"): ("TIME_WAIT", None),
        ("LAST_ACK", "recv_ACK"): ("CLOSED", None),
        ("TIME_WAIT", "timeout"): ("CLOSED", None),
    }
    for _e in ("SYN_SENT", "ESTABLISHED", "FIN_WAIT_1", "FIN_WAIT_2", "CLOSE_WAIT", "CLOSING", "LAST_ACK"):
        tabla[(_e, "recv_RST")] = ("CLOSED", None)
    try:
        return tabla[(estado, evento)]
    except KeyError:
        raise ValueError(f"evento {evento!r} inválido en estado {estado}") from None


def ejecutar_eventos(eventos, inicial="CLOSED"):
    """Aplica `transicion` a cada evento. Devuelve `(estado_final, [segmentos_enviados])`
    (solo los que no son None, en orden)."""
    estado, enviados = inicial, []
    for ev in eventos:
        estado, seg = transicion(estado, ev)
        if seg:
            enviados.append(seg)
    return estado, enviados


def go_back_n(n, ventana, perdidos):
    """Simula Go-Back-N por rondas y devuelve `(transmisiones, rondas)`.

    Modelo: `n` paquetes numerados 0..n-1; ventana de tamaño `ventana` ≥ 1
    (ValueError si no); `perdidos` es el conjunto de números de paquete cuya
    PRIMERA transmisión se pierde (las retransmisiones nunca se pierden).
    Cada ronda el emisor (re)transmite TODOS los paquetes de la ventana
    [base, base+ventana) ∩ [0, n).  El receptor acepta solo en orden: tras una
    pérdida descarta los siguientes de esa ronda.  Al final de la ronda
    base = siguiente paquete esperado (ACK acumulativo).
    """
    if ventana < 1:
        raise ValueError("ventana < 1")
    pendientes = set(perdidos)
    base, tx, rondas = 0, 0, 0
    while base < n:
        rondas += 1
        esperado = base
        for s in range(base, min(base + ventana, n)):
            tx += 1
            if s in pendientes:
                pendientes.discard(s)
            elif s == esperado:
                esperado += 1
        base = esperado
    return tx, rondas


def repeticion_selectiva(n, ventana, perdidos):
    """Igual que `go_back_n` pero con Selective Repeat: el receptor guarda los paquetes
    fuera de orden y el emisor retransmite SOLO los de la ventana aún no recibidos.
    base avanza hasta el primer paquete no recibido.  Devuelve `(transmisiones, rondas)`."""
    if ventana < 1:
        raise ValueError("ventana < 1")
    pendientes = set(perdidos)
    recibidos, base, tx, rondas = set(), 0, 0, 0
    while base < n:
        rondas += 1
        for s in range(base, min(base + ventana, n)):
            if s in recibidos:
                continue
            tx += 1
            if s in pendientes:
                pendientes.discard(s)
            else:
                recibidos.add(s)
        while base in recibidos:
            base += 1
    return tx, rondas


def cwnd_tahoe(rondas, ssthresh, perdidas):
    """Evolución de la ventana de congestión (TCP Tahoe) en `rondas` RTT.

    cwnd empieza en 1.  Devuelve la lista con el cwnd USADO en cada ronda.
    Tras cada ronda:
      * si hubo pérdida en esa ronda (número de ronda ∈ `perdidas`, contando desde 1):
        ssthresh = max(cwnd // 2, 2) y cwnd = 1;
      * si no y cwnd < ssthresh (slow start): cwnd = min(2*cwnd, ssthresh);
      * si no (congestion avoidance): cwnd += 1.
    """
    cwnd, salida = 1, []
    for r in range(1, rondas + 1):
        salida.append(cwnd)
        if r in perdidas:
            ssthresh = max(cwnd // 2, 2)
            cwnd = 1
        elif cwnd < ssthresh:
            cwnd = min(2 * cwnd, ssthresh)
        else:
            cwnd += 1
    return salida
```

**Complejidad**

| Función | Tiempo | Notas |
|---|---|---|
| `ip_a_int`, `mascara`, `info_subred` | O(1) | aritmética de enteros |
| `subdividir` | O(2^(nuevo − p)) | tamaño de la salida |
| `ruta_mas_especifica` | O(entradas) | los routers usan Tries/TCAM para O(32) |
| `checksum_internet` | O(n) | una pasada |
| `parsear_peticion` | O(n) | n = bytes |
| `decodificar_nombre` | O(longitud + saltos) | saltos acotados |
| `go_back_n`, `repeticion_selectiva` | O(rondas · ventana) | |
| `cwnd_tahoe` | O(rondas) | |


---

## Lab 6 — Shell y servidor HTTP

**Ideas clave**
- **Tokenizar antes de parsear:** separar *palabras* de *operadores* en una primera pasada (con comillas y expansión) deja al parser una gramática trivial: `línea := comando ('|' comando)* ['&']`. Distinguir `("palabra", "|")` de `("op", "|")` es lo que permite que `echo "a|b"` funcione.
- **Tuberías reales:** cada etapa es un proceso; `stdout` de uno es `stdin` del siguiente. El padre debe **cerrar su copia** del extremo de lectura anterior (si no, el productor nunca recibe `SIGPIPE`/EOF correctamente) y **drenar** la salida del último proceso mientras espera (si espera primero con `wait()`, una tubería llena bloquea a todos: *deadlock* clásico; el test con 100 000 líneas lo detecta).
- **Redirecciones:** `>` abre con `wb`, `>>` con `ab`, `<` con `rb`, siempre relativas al `cwd` del shell (no del proceso Python). Los builtins `cd`, `export` y `exit` **deben** ejecutarse en el propio shell porque cambian su estado (un proceso hijo no puede cambiar el directorio ni el entorno de su padre).
- **Código de salida** de una tubería = el de la última etapa (como bash sin `pipefail`). 127 = comando no encontrado.
- **Procesos en segundo plano:** se lanza sin esperar y se guarda el `Popen`; hay que recolectarlos (`wait`) para no dejar **zombis**.
- **Path traversal:** nunca concatenes la ruta del cliente. Decodifica UNA vez, normaliza `.`/`..` con una pila (salir de la raíz = rechazo), rechaza `\`, `:` y bytes de control y, al final, compara `realpath` con la raíz usando `raiz + os.sep` (el prefijo `/srv/www` también es prefijo de `/srv/www-secreto`: error clásico).
- **Servidor concurrente:** un hilo acepta y un pool atiende. Sin **timeouts** de socket, `n` clientes mudos (*slowloris*) ocupan los `n` workers y el servicio se cae; con timeout se recuperan. En Windows `SO_REUSEADDR` permite que dos procesos escuchen el mismo puerto, así que solo se activa en POSIX.
- **Robustez:** límite al tamaño de cabecera, `try/except` que convierte fallos internos en `500`, y cerrar siempre la conexión (`finally`).

### Archivo: `lab06_shell_http.py`
```python
"""Lab 6 · Un mini shell y un servidor HTTP multihilo (preludio de los proyectos).

Parte A — Shell
---------------
`tokenizar` y `parsear` convierten una línea como

    cat < in.txt | grep "hola mundo" | sort >> salida.txt &

en una estructura `Linea`; `Shell.ejecutar` la corre con procesos REALES
(`subprocess.Popen` encadenando tuberías), igual que hace bash con
`fork`/`exec`/`pipe`/`dup2`.  Funciona igual en Windows, macOS y Linux.

Parte B — Servidor HTTP
-----------------------
`ruta_segura` impide el *path traversal* y `ServidorHTTP` sirve archivos
estáticos con sockets TCP reales y un pool de hilos.

Ejecuta los tests con:
    python -m unittest test_lab06_shell_http -v
"""
import os
import posixpath
import socket
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from urllib.parse import unquote


# ==========================================================================
# A. Shell
# ==========================================================================
class ErrorSintaxis(Exception):
    """La línea de comandos está mal formada."""


@dataclass
class Comando:
    args: list
    entrada: str = None       # archivo de `<`
    salida: str = None        # archivo de `>` o `>>`
    anexar: bool = False      # True si fue `>>`


@dataclass
class Linea:
    comandos: list = field(default_factory=list)
    fondo: bool = False       # True si termina en `&`


@dataclass
class Resultado:
    codigo: int
    salida: bytes = b""
    error: bytes = b""


def _expandir(texto, entorno):
    """Sustituye $VAR y ${VAR} (variable inexistente → cadena vacía)."""
    salida, i = [], 0
    while i < len(texto):
        c = texto[i]
        if c == "$" and i + 1 < len(texto):
            if texto[i + 1] == "{":
                fin = texto.find("}", i + 2)
                if fin == -1:
                    raise ErrorSintaxis("falta '}' en ${...}")
                salida.append(entorno.get(texto[i + 2:fin], ""))
                i = fin + 1
                continue
            j = i + 1
            while j < len(texto) and (texto[j].isalnum() or texto[j] == "_"):
                j += 1
            if j > i + 1:
                salida.append(entorno.get(texto[i + 1:j], ""))
                i = j
                continue
        salida.append(c)
        i += 1
    return "".join(salida)


def tokenizar(linea, entorno=None):
    """Divide una línea en tokens `("palabra", texto)` y `("op", simbolo)`.

    * Separadores: espacios y tabulaciones.
    * Operadores (aunque no tengan espacios alrededor): `|`, `<`, `>`, `>>`, `&`.
    * Comillas simples `'...'` (literal) y dobles `"..."` (admiten expansión);
      dentro de ellas los operadores y espacios son texto normal.  Pueden
      pegarse a otro texto: `a"b c"d` es UNA palabra `ab cd`; `""` es la palabra vacía.
    * Comillas sin cerrar → `ErrorSintaxis`.
    * `#` al inicio de una palabra (fuera de comillas) comienza un comentario hasta el final.
    * Si `entorno` NO es None, se expanden `$VAR` y `${VAR}` fuera de comillas simples.
    """
    tokens, actual, hay_palabra, i = [], [], False, 0

    def cerrar():
        nonlocal actual, hay_palabra
        if hay_palabra:
            tokens.append(("palabra", "".join(actual)))
        actual, hay_palabra = [], False

    def texto(t):
        return _expandir(t, entorno) if entorno is not None else t

    while i < len(linea):
        c = linea[i]
        if c in " \t\r\n":
            cerrar()
        elif c == "#" and not hay_palabra:
            break
        elif c in "|<&":
            cerrar()
            tokens.append(("op", c))
        elif c == ">":
            cerrar()
            if linea[i + 1:i + 2] == ">":
                tokens.append(("op", ">>"))
                i += 1
            else:
                tokens.append(("op", ">"))
        elif c in "'\"":
            fin = linea.find(c, i + 1)
            if fin == -1:
                raise ErrorSintaxis("comillas sin cerrar")
            contenido = linea[i + 1:fin]
            actual.append(contenido if c == "'" else texto(contenido))
            hay_palabra = True
            i = fin
        else:
            j = i
            while j < len(linea) and linea[j] not in " \t\r\n|<>&'\"":
                j += 1
            actual.append(texto(linea[i:j]))
            hay_palabra = True
            i = j - 1
        i += 1
    cerrar()
    return tokens


def parsear(linea, entorno=None):
    """Convierte una línea en una `Linea`.

    * Los comandos se separan por `|`.  Cada comando: palabras + redirecciones
      `< archivo`, `> archivo`, `>> archivo` (en cualquier posición).
    * `&` solo puede ir como ÚLTIMO token y marca `fondo=True`.
    * Línea vacía o solo comentario → `Linea([], False)`.
    * `ErrorSintaxis` si: hay un comando vacío (`| ls`, `ls |`, `ls | | wc`);
      una redirección no tiene archivo (`ls >`, `ls > > f`) o el archivo es un operador;
      se repite la misma redirección en un comando (`ls > a > b`, `ls > a >> b`, `cat < a < b`);
      un comando solo tiene redirecciones (`> f`); `&` no está al final.
    """
    tokens = tokenizar(linea, entorno)
    if not tokens:
        return Linea([], False)
    fondo = False
    if tokens[-1] == ("op", "&"):
        fondo = True
        tokens = tokens[:-1]
        if not tokens:
            raise ErrorSintaxis("comando vacío antes de '&'")
    comandos, args, entrada, salida, anexar = [], [], None, None, False
    i = 0
    while i < len(tokens):
        tipo, valor = tokens[i]
        if tipo == "palabra":
            args.append(valor)
        elif valor == "|":
            if not args:
                raise ErrorSintaxis("comando vacío")
            comandos.append(Comando(args, entrada, salida, anexar))
            args, entrada, salida, anexar = [], None, None, False
        elif valor in ("<", ">", ">>"):
            if i + 1 >= len(tokens) or tokens[i + 1][0] != "palabra":
                raise ErrorSintaxis(f"falta archivo después de '{valor}'")
            destino = tokens[i + 1][1]
            if valor == "<":
                if entrada is not None:
                    raise ErrorSintaxis("entrada repetida")
                entrada = destino
            else:
                if salida is not None:
                    raise ErrorSintaxis("salida repetida")
                salida, anexar = destino, valor == ">>"
            i += 1
        else:                                   # '&' en medio de la línea
            raise ErrorSintaxis("'&' solo puede ir al final")
        i += 1
    if not args:
        raise ErrorSintaxis("comando vacío")
    comandos.append(Comando(args, entrada, salida, anexar))
    return Linea(comandos, fondo)


class Shell:
    """Intérprete de comandos con procesos reales.

    Atributos: `cwd` (ruta absoluta del directorio actual), `entorno` (dict de
    variables; por defecto una copia de `os.environ`), `terminado` (bool, True
    tras `exit`), `codigo_salida` (int: código con el que se pidió salir),
    `ultimo` (código del último comando) y `trabajos` (procesos en segundo plano).

    `Shell(cwd=None, entorno=None)`.

    `ejecutar(linea)` → `Resultado(codigo, salida, error)`:
      * Parsea con `parsear(linea, self.entorno)`; un `ErrorSintaxis` produce
        `Resultado(2, b"", <mensaje>\\n)` (sin lanzar excepción).
      * Línea vacía → `Resultado(0)`.
      * Builtins (solo como único comando o como PRIMERA etapa de una tubería):
          `cd [dir]` (sin argumento usa HOME o USERPROFILE; si no existe → código 1),
          `pwd`, `echo [-n] args...`, `export A=1 B=2` (nombre inválido → código 1),
          `exit [n]` (marca `terminado`; n por defecto = `ultimo`; no numérico → código 2).
        Un builtin en otra posición de una tubería → `Resultado(2, ...)`.
      * Programas externos: `subprocess.Popen` encadenando `stdout → stdin`, con
        `cwd=self.cwd` y `env=self.entorno`.  Código de salida = el de la ÚLTIMA etapa.
        Programa inexistente → código 127 y mensaje en `error`.
      * Redirecciones relativas a `self.cwd`: `<` (si no existe → código 1), `>` trunca, `>>` agrega.
        Con `>`/`>>` en la última etapa `salida` queda vacío. Si una etapa intermedia
        redirige su salida, la siguiente recibe entrada vacía.
      * Con `&` (fondo) se lanza todo SIN esperar, se guarda en `self.trabajos`
        y se devuelve `Resultado(0)`.
      * La salida estándar de la última etapa se captura en `salida`; los errores
        de todas las etapas se capturan en `error`.
    `esperar_trabajos()` espera los procesos en segundo plano y devuelve la lista de códigos.
    """

    def __init__(self, cwd=None, entorno=None):
        self.cwd = os.path.abspath(cwd or os.getcwd())
        self.entorno = dict(os.environ if entorno is None else entorno)
        self.terminado = False
        self.codigo_salida = 0
        self.ultimo = 0
        self.trabajos = []

    # --- utilidades -------------------------------------------------------
    def _ruta(self, nombre):
        return os.path.join(self.cwd, nombre)

    BUILTINS = ("cd", "pwd", "echo", "export", "exit")

    def _builtin(self, cmd):
        """Ejecuta un builtin y devuelve (codigo, salida_bytes, error_bytes)."""
        nombre, *a = cmd.args
        if nombre == "pwd":
            return 0, (self.cwd + "\n").encode(), b""
        if nombre == "echo":
            sin_nl = bool(a) and a[0] == "-n"
            if sin_nl:
                a = a[1:]
            return 0, (" ".join(a) + ("" if sin_nl else "\n")).encode(), b""
        if nombre == "cd":
            destino = a[0] if a else self.entorno.get("HOME") or self.entorno.get("USERPROFILE")
            if not destino:
                return 1, b"", b"cd: HOME no definido\n"
            nueva = os.path.abspath(os.path.join(self.cwd, destino))
            if not os.path.isdir(nueva):
                return 1, b"", f"cd: no existe el directorio: {destino}\n".encode()
            self.cwd = nueva
            return 0, b"", b""
        if nombre == "export":
            for par in a:
                var, sep, valor = par.partition("=")
                if not sep or not (var and (var[0].isalpha() or var[0] == "_")
                                   and all(ch.isalnum() or ch == "_" for ch in var)):
                    return 1, b"", f"export: argumento inválido: {par}\n".encode()
                self.entorno[var] = valor
            return 0, b"", b""
        if nombre == "exit":
            try:
                codigo = int(a[0]) if a else self.ultimo
            except ValueError:
                return 2, b"", b"exit: se requiere un numero\n"
            self.terminado = True
            self.codigo_salida = codigo
            return codigo, b"", b""
        raise AssertionError(nombre)

    def _abrir(self, nombre, modo):
        return open(self._ruta(nombre), modo)

    # --- ejecución ----------------------------------------------------------
    def ejecutar(self, linea):
        try:
            parsed = parsear(linea, self.entorno)
        except ErrorSintaxis as e:
            self.ultimo = 2
            return Resultado(2, b"", f"sintaxis: {e}\n".encode())
        if not parsed.comandos:
            return Resultado(0)
        r = self._correr(parsed)
        self.ultimo = r.codigo
        return r

    def _correr(self, parsed):
        cmds = parsed.comandos
        for k, c in enumerate(cmds):
            if c.args[0] in self.BUILTINS and k > 0:
                return Resultado(2, b"", f"{c.args[0]}: builtin solo como primera etapa\n".encode())
        abiertos, procesos = [], []
        errfile = tempfile.TemporaryFile()
        try:
            previo_stdout = None
            datos_iniciales = None
            for k, c in enumerate(cmds):
                ultimo = k == len(cmds) - 1
                # --- entrada ---
                if c.entrada:
                    try:
                        f = self._abrir(c.entrada, "rb")
                    except OSError:
                        return Resultado(1, b"", f"no se puede abrir: {c.entrada}\n".encode())
                    abiertos.append(f)
                    stdin = f
                    if previo_stdout is not None and previo_stdout not in abiertos:
                        previo_stdout.close()      # la tubería anterior queda sin lector
                elif k == 0:
                    stdin = subprocess.DEVNULL
                else:
                    stdin = previo_stdout if previo_stdout is not None else subprocess.DEVNULL
                # --- salida ---
                stdout = subprocess.DEVNULL if (parsed.fondo and ultimo) else subprocess.PIPE
                archivo_salida = None
                if c.salida:
                    try:
                        archivo_salida = self._abrir(c.salida, "ab" if c.anexar else "wb")
                    except OSError:
                        return Resultado(1, b"", f"no se puede escribir: {c.salida}\n".encode())
                    abiertos.append(archivo_salida)
                    stdout = archivo_salida
                # --- builtin como primera etapa ---
                if k == 0 and c.args[0] in self.BUILTINS:
                    codigo, out, err = self._builtin(c)
                    errfile.write(err)
                    if archivo_salida is not None:
                        archivo_salida.write(out)
                        out = b""
                    if ultimo:
                        return Resultado(codigo, out, err)
                    tmp = tempfile.TemporaryFile()
                    abiertos.append(tmp)
                    tmp.write(out)
                    tmp.seek(0)
                    previo_stdout = tmp
                    continue
                try:
                    p = subprocess.Popen(c.args, cwd=self.cwd, env=self.entorno, stdin=stdin,
                                         stdout=stdout, stderr=errfile)
                except OSError:
                    for q in procesos:
                        q.kill()
                    return Resultado(127, b"", f"comando no encontrado: {c.args[0]}\n".encode())
                procesos.append(p)
                if previo_stdout is not None and hasattr(previo_stdout, "close") and k > 0 \
                        and previo_stdout not in abiertos:
                    previo_stdout.close()          # el padre ya no necesita su extremo de la tubería
                previo_stdout = p.stdout if archivo_salida is None else None
            if parsed.fondo:
                self.trabajos.extend(procesos)
                return Resultado(0)
            ultimo_p = procesos[-1]
            salida = b""
            if ultimo_p.stdout is not None:
                salida = ultimo_p.stdout.read()
                ultimo_p.stdout.close()
            for p in procesos:
                p.wait()
            errfile.seek(0)
            return Resultado(ultimo_p.returncode, salida, errfile.read())
        finally:
            errfile.close()          # los hijos conservan su propia copia del descriptor
            for f in abiertos:
                try:
                    f.close()
                except OSError:
                    pass

    def esperar_trabajos(self):
        codigos = [p.wait() for p in self.trabajos]
        for p in self.trabajos:
            if p.stdout is not None:
                p.stdout.close()
        self.trabajos = []
        return codigos


# ==========================================================================
# B. Servidor HTTP
# ==========================================================================
def ruta_segura(raiz, ruta_http):
    """Traduce la ruta de una petición a una ruta del sistema de archivos DENTRO de `raiz`.

    Devuelve la ruta (`os.path.realpath`) o `None` si no es segura.  `ruta_http`
    es la ruta tal como llegó (sin query-string) y puede traer %XX.  Reglas:
      * Se decodifican los %XX UNA vez.  Si empieza sin '/' → None.
      * Se rechaza (None) cualquier ruta con NUL u otros caracteres de control,
        con `\\` o con un segmento que contenga ':' (unidades de disco de Windows).
      * Se normalizan `.` y `..`; si en algún momento `..` saldría de la raíz → None
        (así `/a/../b` vale `/b`, pero `/../x`, `/%2e%2e/x` y `/..%2fx` no).
      * Las barras repetidas se ignoran.  `/` devuelve la propia raíz.
      * El resultado final (tras `realpath`, que sigue enlaces simbólicos) debe
        quedar dentro de `raiz`; si no → None.
    No exige que el archivo exista.
    """
    ruta = unquote(ruta_http)
    if not ruta.startswith("/"):
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in ruta) or "\\" in ruta:
        return None
    pila = []
    for seg in ruta.split("/"):
        if seg in ("", "."):
            continue
        if ":" in seg:
            return None
        if seg == "..":
            if not pila:
                return None
            pila.pop()
        else:
            pila.append(seg)
    base = os.path.realpath(raiz)
    destino = os.path.realpath(os.path.join(base, *pila)) if pila else base
    if destino != base and not destino.startswith(base + os.sep):
        return None
    return destino


_FRASES = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found",
           405: "Method Not Allowed", 500: "Internal Server Error", 505: "HTTP Version Not Supported"}
_MIME = {"html": "text/html; charset=utf-8", "css": "text/css; charset=utf-8",
         "js": "text/javascript; charset=utf-8", "txt": "text/plain; charset=utf-8",
         "json": "application/json", "png": "image/png", "jpg": "image/jpeg",
         "jpeg": "image/jpeg", "gif": "image/gif", "svg": "image/svg+xml",
         "ico": "image/x-icon", "pdf": "application/pdf"}


class ServidorHTTP:
    """Servidor HTTP/1.1 de archivos estáticos con pool de hilos.

    `ServidorHTTP(raiz, host="127.0.0.1", puerto=0, workers=4, timeout=2.0)`
      * `puerto=0` pide un puerto libre al sistema; tras `iniciar()` el atributo
        `puerto` contiene el real.  `peticiones` cuenta las peticiones atendidas.
      * `iniciar()`: crea el socket (`SO_REUSEADDR` solo en POSIX: en Windows ese flag
        permite "robar" un puerto ocupado y el test de puerto ocupado fallaría), `listen`, lanza un hilo que
        acepta conexiones y las despacha a un pool de `workers` hilos. Devuelve `self`.
      * `detener()`: deja de aceptar, cierra el socket y el pool (idempotente).
      * Context manager: `with ServidorHTTP(raiz) as s:` inicia y detiene.

    Comportamiento por conexión (una petición por conexión, `Connection: close`):
      * `timeout` segundos máximo esperando datos del cliente; si expira, se cierra.
        Un cliente lento o muerto NO debe bloquear a los demás más que ese tiempo.
      * Cabecera máxima: 16 KiB (si no termina en CRLFCRLF antes → 400).
      * Línea de petición mal formada o cabeceras inválidas → 400; versión HTTP/x.y
        distinta de 1.0/1.1 → 505; método distinto de GET/HEAD → 405 con `Allow: GET, HEAD`.
      * `ruta_segura(raiz, ruta)` es None → 403.  La query-string se ignora.
      * Directorio → su `index.html` si existe, si no 404.  Archivo inexistente → 404.
      * 200 con `Content-Type` (por extensión; desconocida → application/octet-stream)
        y `Content-Length`; HEAD envía las mismas cabeceras sin cuerpo.
      * Cualquier excepción inesperada → 500 (el servidor no se cae).
    Los errores llevan un cuerpo de texto corto (p. ej. '404 Not Found').
    """

    def __init__(self, raiz, host="127.0.0.1", puerto=0, workers=4, timeout=2.0):
        self.raiz = os.path.abspath(raiz)
        self.host = host
        self.puerto = puerto
        self.workers = workers
        self.timeout = timeout
        self.peticiones = 0
        self._lock = threading.Lock()
        self._sock = None
        self._pool = None
        self._hilo = None
        self._activo = False

    def __enter__(self):
        return self.iniciar()

    def __exit__(self, *exc):
        self.detener()
        return False

    def iniciar(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":          # en Windows SO_REUSEADDR permitiría robar un puerto ocupado
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._sock.bind((self.host, self.puerto))
        except OSError:
            self._sock.close()       # no dejar el socket abierto si el puerto está ocupado
            raise
        self._sock.listen(128)
        self._sock.settimeout(0.1)
        self.puerto = self._sock.getsockname()[1]
        self._pool = ThreadPoolExecutor(max_workers=self.workers)
        self._activo = True
        self._hilo = threading.Thread(target=self._aceptar, daemon=True)
        self._hilo.start()
        return self

    def detener(self):
        if not self._activo:
            return
        self._activo = False
        self._hilo.join(5)
        self._sock.close()
        self._pool.shutdown(wait=False, cancel_futures=True)

    def _aceptar(self):
        while self._activo:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self._pool.submit(self._atender, conn)

    def _leer_cabecera(self, conn):
        datos = b""
        while b"\r\n\r\n" not in datos:
            if len(datos) > 16384:
                return None
            trozo = conn.recv(4096)
            if not trozo:
                return None
            datos += trozo
        return datos.split(b"\r\n\r\n", 1)[0]

    def _atender(self, conn):
        try:
            conn.settimeout(self.timeout)
            try:
                cabecera = self._leer_cabecera(conn)
            except (socket.timeout, OSError):
                return
            if cabecera is None:
                self._enviar(conn, 400, b"400 Bad Request")
                return
            try:
                codigo, cuerpo, cabs, solo_cabecera = self._responder(cabecera)
            except Exception:                            # noqa: BLE001
                codigo, cuerpo, cabs, solo_cabecera = 500, b"500 Internal Server Error", {}, False
            self._enviar(conn, codigo, cuerpo, cabs, solo_cabecera)
            with self._lock:
                self.peticiones += 1
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def _responder(self, cabecera):
        try:
            lineas = cabecera.decode("ascii").split("\r\n")
        except UnicodeDecodeError:
            return 400, b"400 Bad Request", {}, False
        partes = lineas[0].split(" ")
        if len(partes) != 3 or not all(partes):
            return 400, b"400 Bad Request", {}, False
        metodo, objetivo, version = partes
        if not version.startswith("HTTP/"):
            return 400, b"400 Bad Request", {}, False
        if version not in ("HTTP/1.0", "HTTP/1.1"):
            return 505, b"505 HTTP Version Not Supported", {}, False
        for linea in lineas[1:]:
            nombre, sep, _ = linea.partition(":")
            if not sep or not nombre or nombre != nombre.strip():
                return 400, b"400 Bad Request", {}, False
        if not objetivo.startswith("/"):
            return 400, b"400 Bad Request", {}, False
        if metodo not in ("GET", "HEAD"):
            return 405, b"405 Method Not Allowed", {"Allow": "GET, HEAD"}, False
        ruta = objetivo.split("?", 1)[0]
        real = ruta_segura(self.raiz, ruta)
        if real is None:
            return 403, b"403 Forbidden", {}, False
        if os.path.isdir(real):
            real = os.path.join(real, "index.html")
        if not os.path.isfile(real):
            return 404, b"404 Not Found", {}, False
        with open(real, "rb") as f:
            datos = f.read()
        ext = real.rsplit(".", 1)[-1].lower() if "." in os.path.basename(real) else ""
        tipo = _MIME.get(ext, "application/octet-stream")
        return 200, datos, {"Content-Type": tipo}, metodo == "HEAD"

    def _enviar(self, conn, codigo, cuerpo, cabeceras=None, solo_cabecera=False):
        cab = {"Content-Type": "text/plain; charset=utf-8"} if codigo != 200 else {}
        cab.update(cabeceras or {})
        cab["Content-Length"] = str(len(cuerpo))
        cab["Connection"] = "close"
        texto = f"HTTP/1.1 {codigo} {_FRASES.get(codigo, 'Unknown')}\r\n"
        texto += "".join(f"{k}: {v}\r\n" for k, v in cab.items()) + "\r\n"
        conn.sendall(texto.encode("ascii") + (b"" if solo_cabecera else cuerpo))
        try:
            conn.shutdown(socket.SHUT_WR)
        except OSError:
            pass
```

**Complejidad**

| Función / clase | Tiempo | Notas |
|---|---|---|
| `tokenizar`, `parsear` | O(n) | una pasada |
| `Shell.ejecutar` (k etapas) | O(k) procesos | el coste real lo domina el SO (fork/exec) |
| `ruta_segura` | O(segmentos) | más `realpath` (syscalls) |
| `ServidorHTTP` | O(tamaño del archivo) por petición | concurrencia acotada por `workers` |
