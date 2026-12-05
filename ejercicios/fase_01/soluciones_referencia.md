# Soluciones de referencia — Fase 1

> **No mires esto antes de intentarlo.** Regla: 30 minutos de intento real por reto. Si te bloqueas, lee solo la sección de *Idea clave*, vuelve a intentarlo, y solo al final compara con el código.
>
> Cada bloque `python` bajo un encabezado `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite).

Notación: `n` = tamaño de la entrada, `d` = nº de dígitos/bits.

---

## Lab 1 — Binario y bits

**Ideas clave**
- Conversión a binario: dividir entre 2 y leer restos al revés → `O(d)` con `d = log₂ n`.
- Complemento a dos: `n & máscara` convierte un negativo en su patrón sin signo (Python tiene enteros infinitos, por eso se enmascara). Decodificar: si el bit más alto es 1, restar `2^bits`.
- `n & (n-1)` apaga el bit 1 más bajo → potencia de 2 si el resultado es 0; contar bits = cuántas veces se puede apagar.
- Floats: comparar con tolerancia.

### Archivo: `lab01_binario.py`
```python
import math


def a_binario(n: int) -> str:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    if n == 0:
        return "0"
    bits = []
    while n > 0:
        bits.append(str(n % 2))
        n //= 2
    return "".join(reversed(bits))


def de_binario(s: str) -> int:
    if not s or any(c not in "01" for c in s):
        raise ValueError(f"binario inválido: {s!r}")
    resultado = 0
    for c in s:
        resultado = resultado * 2 + int(c)     # Horner
    return resultado


def a_hex(n: int) -> str:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    if n == 0:
        return "0"
    digitos = "0123456789ABCDEF"
    out = []
    while n > 0:
        out.append(digitos[n % 16])
        n //= 16
    return "".join(reversed(out))


def complemento_a_dos(n: int, bits: int = 8) -> str:
    minimo = -(1 << (bits - 1))
    maximo = (1 << (bits - 1)) - 1
    if not (minimo <= n <= maximo):
        raise ValueError(f"{n} no cabe en {bits} bits")
    sin_signo = n & ((1 << bits) - 1)          # máscara de `bits` unos
    return a_binario(sin_signo).zfill(bits)


def de_complemento_a_dos(patron: str) -> int:
    valor = de_binario(patron)                  # valida el patrón
    if patron[0] == "1":                        # bit de signo activo
        valor -= 1 << len(patron)
    return valor


def es_potencia_de_2(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0


def contar_bits(n: int) -> int:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    cuenta = 0
    while n:
        n &= n - 1          # Kernighan: apaga el bit 1 menos significativo
        cuenta += 1
    return cuenta


def bit_activo(n: int, i: int) -> bool:
    if i < 0:
        raise ValueError("i debe ser >= 0")
    return ((n >> i) & 1) == 1


def xor(a: bool, b: bool) -> bool:
    """XOR usando solo and/or/not."""
    return (a and not b) or (not a and b)


def flotantes_casi_iguales(a: float, b: float, tolerancia: float = 1e-9) -> bool:
    return math.isclose(a, b, rel_tol=0.0, abs_tol=tolerancia)


def bytes_utf8(texto: str) -> int:
    return len(texto.encode("utf-8"))
```
**Complejidad:** `a_binario`, `de_binario`, `a_hex`: O(d). `es_potencia_de_2`, `bit_activo`: O(1). `contar_bits`: O(k) con k = bits en 1 (mejor que recorrer todos).
**Criterio de ingeniero:** `xor` devuelve a veces un bool y a veces otro tipo si pasas no-bools; con tipos `bool` es seguro. En producción usarías `a != b` (para bool) o `a ^ b`; el reto prohíbe esos operadores solo para practicar lógica.

---

## Lab 2 — Texto

**Ideas clave**
- Normalizar antes de comparar (minúsculas, filtrar alfanuméricos).
- `Counter` + ordenación con clave compuesta `(-cantidad, palabra)` para desempates deterministas.
- César: aritmética modular `(c - base + k) % 26 + base`.
- Anagrama: comparar los multiconjuntos de letras (`Counter` o `sorted`).
- RLE: recorrer acumulando; descompresión con regex `(\D)(\d+)`.

### Archivo: `lab02_texto.py`
```python
import re
from collections import Counter


def es_palindromo(texto: str) -> bool:
    limpio = [c.lower() for c in texto if c.isalnum()]
    return limpio == limpio[::-1]


def tokenizar(texto: str) -> list:
    return re.findall(r"[a-záéíóúñü]+", texto.lower())


def top_palabras(texto: str, n: int = 3) -> list:
    cuentas = Counter(tokenizar(texto))
    ordenadas = sorted(cuentas.items(), key=lambda par: (-par[1], par[0]))
    return ordenadas[:n]


def cifrado_cesar(texto: str, desplazamiento: int) -> str:
    resultado = []
    for c in texto:
        if "a" <= c <= "z":
            base = ord("a")
        elif "A" <= c <= "Z":
            base = ord("A")
        else:
            resultado.append(c)
            continue
        resultado.append(chr((ord(c) - base + desplazamiento) % 26 + base))
    return "".join(resultado)


def son_anagramas(a: str, b: str) -> bool:
    def normalizar(t):
        return Counter(t.lower().replace(" ", ""))
    return normalizar(a) == normalizar(b)


def comprimir_rle(texto: str) -> str:
    if not texto:
        return ""
    partes = []
    actual, cuenta = texto[0], 1
    for c in texto[1:]:
        if c == actual:
            cuenta += 1
        else:
            partes.append(f"{actual}{cuenta}")
            actual, cuenta = c, 1
    partes.append(f"{actual}{cuenta}")
    return "".join(partes)


def descomprimir_rle(comprimido: str) -> str:
    return "".join(letra * int(n) for letra, n in re.findall(r"(\D)(\d+)", comprimido))


def invertir_palabras(frase: str) -> str:
    return " ".join(reversed(frase.split()))
```
**Complejidad:** todas O(n) (ordenar en `top_palabras` es O(u log u) con u palabras únicas). `son_anagramas` con `sorted` sería O(n log n); `Counter` lo deja en O(n).
**Criterio de ingeniero:** `es_palindromo` crea una lista auxiliar O(n); la versión de dos punteros es O(1) espacio pero más larga. Elige legibilidad salvo que el perfilado diga lo contrario.

---

## Lab 3 — Recursión

**Ideas clave**
- Caso base primero; cada llamada reduce el problema.
- `fib`: memoización convierte O(2ⁿ) en O(n).
- `potencia_rapida`: `x^e = (x^(e//2))² · (x si e es impar)` → O(log e).
- Permutaciones: fija cada elemento como primero y permuta el resto.
- Subconjuntos: para cada elemento, "con él" o "sin él".
- Hanoi: mover n-1 al auxiliar, mover el mayor, mover n-1 sobre él.
- Cambio de monedas: `formas(monto, i) = formas(monto - m_i, i) + formas(monto, i+1)`.

### Archivo: `lab03_recursion.py`
```python
from functools import lru_cache


def factorial(n: int) -> int:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    if n == 0:
        return 1
    return n * factorial(n - 1)


def suma_digitos(n: int) -> int:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    if n < 10:
        return n
    return n % 10 + suma_digitos(n // 10)


@lru_cache(maxsize=None)
def _fib(n: int) -> int:
    if n < 2:
        return n
    return _fib(n - 1) + _fib(n - 2)


def fib(n: int) -> int:
    if n < 0:
        raise ValueError("n debe ser >= 0")
    return _fib(n)


def aplanar(lista: list) -> list:
    resultado = []
    for x in lista:
        if isinstance(x, list):
            resultado.extend(aplanar(x))
        else:
            resultado.append(x)
    return resultado


def potencia_rapida(base: int, exp: int) -> int:
    if exp < 0:
        raise ValueError("exp debe ser >= 0")
    if exp == 0:
        return 1
    mitad = potencia_rapida(base, exp // 2)
    if exp % 2 == 0:
        return mitad * mitad
    return mitad * mitad * base


def permutaciones(items: list) -> list:
    if len(items) == 0:
        return [[]]
    resultado = []
    for i, x in enumerate(items):
        resto = items[:i] + items[i + 1:]
        for p in permutaciones(resto):
            resultado.append([x] + p)
    return resultado


def subconjuntos(items: list) -> list:
    if not items:
        return [[]]
    primero, resto = items[0], items[1:]
    sin = subconjuntos(resto)
    con = [[primero] + s for s in sin]
    return sin + con


def hanoi(n: int, origen: str = "A", destino: str = "C", auxiliar: str = "B") -> list:
    if n == 0:
        return []
    return (
        hanoi(n - 1, origen, auxiliar, destino)
        + [(origen, destino)]
        + hanoi(n - 1, auxiliar, destino, origen)
    )


def busqueda_binaria(xs: list, objetivo, lo: int = 0, hi: int = None) -> int:
    if hi is None:
        hi = len(xs) - 1
    if lo > hi:
        return -1
    medio = (lo + hi) // 2
    if xs[medio] == objetivo:
        return medio
    if xs[medio] < objetivo:
        return busqueda_binaria(xs, objetivo, medio + 1, hi)
    return busqueda_binaria(xs, objetivo, lo, medio - 1)


def contar_cambio(monedas: list, monto: int) -> int:
    monedas = tuple(monedas)

    @lru_cache(maxsize=None)
    def formas(restante: int, i: int) -> int:
        if restante == 0:
            return 1
        if restante < 0 or i == len(monedas):
            return 0
        # usar la moneda i (otra vez) o pasar a la siguiente
        return formas(restante - monedas[i], i) + formas(restante, i + 1)

    return formas(monto, 0)
```
**Complejidad**

| Función | Tiempo | Espacio (pila) |
|---|---|---|
| `factorial`, `suma_digitos` | O(n) / O(d) | O(n) / O(d) |
| `fib` (memo) | O(n) | O(n) |
| `aplanar` | O(total de elementos) | O(profundidad) |
| `potencia_rapida` | O(log exp) multiplicaciones | O(log exp) |
| `permutaciones` | O(n · n!) | O(n · n!) por la salida |
| `subconjuntos` | O(n · 2ⁿ) | O(n · 2ⁿ) |
| `hanoi` | O(2ⁿ) | O(n) profundidad |
| `busqueda_binaria` | O(log n) | O(log n) (iterativa: O(1)) |
| `contar_cambio` | O(monto · k) | O(monto · k) |

**Criterio de ingeniero:** Python no optimiza recursión de cola; para listas de miles de elementos conviene iterar. `busqueda_binaria` aquí es didáctica: en producción usa `bisect`. Los `lru_cache` de nivel de módulo (`_fib`) comparten caché entre llamadas; con `contar_cambio` la caché es local a cada llamada para no mezclar monedas distintas.

---

## Lab 4 — Orden superior

**Ideas clave**
- `componer` con `reduce` de derecha a izquierda.
- Closure + `nonlocal` para estado privado.
- Decorador = función que recibe y devuelve función; `functools.wraps` conserva metadatos.
- Fábrica de decoradores = una capa extra de función.
- Trampa del closure en bucles: fijar el valor con un parámetro por defecto o con otra función fábrica.

### Archivo: `lab04_orden_superior.py`
```python
import functools


def componer(*funciones):
    def compuesta(x):
        for f in reversed(funciones):
            x = f(x)
        return x
    return compuesta


def aplicar_n_veces(f, n: int, x):
    if n < 0:
        raise ValueError("n debe ser >= 0")
    for _ in range(n):
        x = f(x)
    return x


def crear_contador(inicio: int = 0, paso: int = 1):
    valor = inicio

    def siguiente():
        nonlocal valor
        valor += paso
        return valor
    return siguiente


def memoizar(f):
    cache = {}

    @functools.wraps(f)
    def envoltura(*args):
        if args not in cache:
            cache[args] = f(*args)
        return cache[args]
    return envoltura


def reintentar(max_intentos: int, excepciones: tuple = (Exception,)):
    if max_intentos < 1:
        raise ValueError("max_intentos debe ser >= 1")

    def decorador(f):
        @functools.wraps(f)
        def envoltura(*args, **kwargs):
            ultima = None
            for _ in range(max_intentos):
                try:
                    return f(*args, **kwargs)
                except excepciones as e:
                    ultima = e
            raise ultima
        return envoltura
    return decorador


def agrupar_por(items, clave):
    grupos = {}
    for item in items:
        grupos.setdefault(clave(item), []).append(item)
    return grupos


def fibonacci_hasta(limite: int):
    a, b = 0, 1
    while a <= limite:
        yield a
        a, b = b, a + b


def crear_multiplicadores(n: int):
    def fabrica(i):
        return lambda x: x * i
    return [fabrica(i) for i in range(n)]
```
**Complejidad:** `componer`: O(k) por llamada (k funciones). `memoizar`: O(1) esperado por consulta, O(#argumentos distintos) memoria — cuidado con fugas de memoria en cachés sin límite. `reintentar`: O(max_intentos). `fibonacci_hasta`: O(log límite) elementos, O(1) memoria (perezoso).
**Criterio de ingeniero:** en un `reintentar` real añade *backoff exponencial con jitter* y registra cada fallo; reintentar operaciones **no idempotentes** (p. ej. cobrar un pago) es peligroso.

---

## Lab 5 — Cuenta bancaria y JSON atómico

**Ideas clave**
- Validar en la frontera y proteger el invariante "saldo ≥ 0".
- Rechazar `bool` explícitamente: en Python `True` es instancia de `int`.
- Propiedades sin setter = solo lectura. Devolver copias de colecciones internas (**copia defensiva**).
- Escritura atómica: temporal en el mismo directorio + `os.replace`; limpieza en `except`.
- `raise ... from e` conserva la causa original.

### Archivo: `lab05_cuenta.py`
```python
import json
import os
import tempfile
from pathlib import Path


class GestorError(Exception):
    """Base de los errores del dominio."""


class FondosInsuficientes(GestorError):
    def __init__(self, saldo: int, pedido: int):
        super().__init__(f"saldo {saldo} insuficiente para retirar {pedido}")
        self.saldo = saldo
        self.pedido = pedido


def _es_entero_estricto(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


class CuentaBancaria:
    def __init__(self, titular: str, saldo_centavos: int = 0):
        if not isinstance(titular, str) or not titular.strip():
            raise ValueError("titular debe ser un texto no vacío")
        if not _es_entero_estricto(saldo_centavos) or saldo_centavos < 0:
            raise ValueError("saldo inicial debe ser un entero >= 0")
        self._titular = titular
        self._saldo = saldo_centavos
        self._historial = []

    @property
    def titular(self) -> str:
        return self._titular

    @property
    def saldo(self) -> int:
        return self._saldo

    @property
    def historial(self) -> list:
        return list(self._historial)           # copia defensiva

    @staticmethod
    def _validar_monto(monto) -> None:
        if not _es_entero_estricto(monto) or monto <= 0:
            raise ValueError("monto debe ser un entero > 0")

    def depositar(self, monto: int) -> None:
        self._validar_monto(monto)
        self._saldo += monto
        self._historial.append(("deposito", monto))

    def retirar(self, monto: int) -> None:
        self._validar_monto(monto)
        if monto > self._saldo:
            raise FondosInsuficientes(self._saldo, monto)
        self._saldo -= monto
        self._historial.append(("retiro", monto))

    def to_dict(self) -> dict:
        return {
            "titular": self._titular,
            "saldo_centavos": self._saldo,
            "historial": [[tipo, monto] for tipo, monto in self._historial],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "CuentaBancaria":
        cuenta = cls(d["titular"], d["saldo_centavos"])
        cuenta._historial = [(tipo, monto) for tipo, monto in d["historial"]]
        return cuenta

    def __repr__(self) -> str:
        return f"CuentaBancaria(titular={self._titular!r}, saldo={self._saldo})"


def guardar_json(ruta, datos) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def cargar_json(ruta, por_defecto=None):
    ruta = Path(ruta)
    if not ruta.exists():
        return por_defecto
    try:
        with ruta.open(encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise GestorError(f"JSON corrupto en {ruta}: {e}") from e
```
**Complejidad:** operaciones de cuenta O(1); `historial` O(m) por la copia; JSON O(tamaño).
**Criterio de ingeniero:**
- Se guarda el saldo y además el historial: es redundante (el saldo es derivable). En producción preferirías guardar solo el historial (*event sourcing* ligero) y recalcular, o validar la consistencia al cargar.
- `os.replace` es atómico en el mismo volumen; para durabilidad total en fallos eléctricos faltaría `f.flush(); os.fsync(f.fileno())` antes del reemplazo.

---

## Lab 6 — Clon de `wc` y `grep`

**Ideas clave**
- Separar **lógica pura** (`contar_texto`, `filtrar_lineas`) de **I/O** (`ejecutar_*`).
- Las funciones `ejecutar_*` devuelven `(código, stdout, stderr)`: testeables sin procesos.
- Mismos códigos de salida que `grep`: 0 / 1 / 2.
- Leer archivos como bytes para contar bytes reales; decodificar con `errors="replace"` para no fallar con archivos binarios.
- `str.splitlines()` maneja `\n` y `\r\n`.

### Archivo: `lab06_wc.py`
```python
import re
from pathlib import Path


def contar_texto(texto: str) -> tuple:
    return texto.count("\n"), len(texto.split()), len(texto.encode("utf-8"))


def filtrar_lineas(lineas, patron, ignorar_mayusculas=False, invertir=False,
                   regex=False) -> list:
    flags = re.IGNORECASE if ignorar_mayusculas else 0
    if regex:
        compilado = re.compile(patron, flags)

        def coincide(linea):
            return compilado.search(linea) is not None
    elif ignorar_mayusculas:
        minus = patron.lower()

        def coincide(linea):
            return minus in linea.lower()
    else:
        def coincide(linea):
            return patron in linea

    return [(i, l) for i, l in enumerate(lineas, start=1) if coincide(l) != invertir]


def _separar_argumentos(argv, permitidas):
    """Devuelve (opciones, posicionales, opcion_invalida|None)."""
    opciones, posicionales = set(), []
    for arg in argv:
        if arg.startswith("-") and len(arg) > 1:
            for ch in arg[1:]:
                if ch not in permitidas:
                    return opciones, posicionales, ch
                opciones.add(ch)
        else:
            posicionales.append(arg)
    return opciones, posicionales, None


def ejecutar_wc(argv: list, stdin: str = "") -> tuple:
    opciones, archivos, invalida = _separar_argumentos(argv, "lwc")
    if invalida:
        return 2, "", f"wc: opción inválida -- '{invalida}'\n"
    if not opciones:
        opciones = {"l", "w", "c"}

    def formatear(cuentas, nombre=None):
        lineas, palabras, nbytes = cuentas
        columnas = []
        if "l" in opciones:
            columnas.append(f"{lineas:>7}")
        if "w" in opciones:
            columnas.append(f"{palabras:>7}")
        if "c" in opciones:
            columnas.append(f"{nbytes:>7}")
        return " ".join(columnas) + (f" {nombre}" if nombre else "") + "\n"

    if not archivos:
        return 0, formatear(contar_texto(stdin)), ""

    salida, errores, codigo = [], [], 0
    total = [0, 0, 0]
    for nombre in archivos:
        try:
            crudo = Path(nombre).read_bytes()
        except OSError:
            errores.append(f"wc: {nombre}: No such file or directory\n")
            codigo = 1
            continue
        texto = crudo.decode("utf-8", errors="replace")
        lineas, palabras, _ = contar_texto(texto)
        cuentas = (lineas, palabras, len(crudo))
        total = [t + c for t, c in zip(total, cuentas)]
        salida.append(formatear(cuentas, nombre))
    if len(archivos) > 1:
        salida.append(formatear(tuple(total), "total"))
    return codigo, "".join(salida), "".join(errores)


def ejecutar_grep(argv: list, stdin: str = "") -> tuple:
    opciones, posicionales, invalida = _separar_argumentos(argv, "nivE")
    if invalida:
        return 2, "", f"grep: opción inválida -- '{invalida}'\n"
    if not posicionales:
        return 2, "", "grep: falta el patrón\n"
    patron, archivos = posicionales[0], posicionales[1:]

    entradas, errores, hubo_error = [], [], False
    if archivos:
        for nombre in archivos:
            try:
                texto = Path(nombre).read_bytes().decode("utf-8", errors="replace")
            except OSError:
                errores.append(f"grep: {nombre}: No such file or directory\n")
                hubo_error = True
                continue
            entradas.append((nombre, texto))
    else:
        entradas.append((None, stdin))

    prefijar_archivo = len(archivos) > 1
    salida, hubo_coincidencia = [], False
    try:
        for nombre, texto in entradas:
            encontradas = filtrar_lineas(
                texto.splitlines(), patron,
                ignorar_mayusculas="i" in opciones,
                invertir="v" in opciones,
                regex="E" in opciones,
            )
            for numero, linea in encontradas:
                hubo_coincidencia = True
                partes = []
                if prefijar_archivo:
                    partes.append(nombre)
                if "n" in opciones:
                    partes.append(str(numero))
                partes.append(linea)
                salida.append(":".join(partes) + "\n")
    except re.error as e:
        return 2, "", f"grep: patrón inválido: {e}\n"

    if hubo_error:
        codigo = 2
    else:
        codigo = 0 if hubo_coincidencia else 1
    return codigo, "".join(salida), "".join(errores)
```
**Complejidad:** O(total de bytes) en tiempo; memoria O(tamaño del archivo) porque se lee entero.
**Camino a producción (Proyecto 2 avanzado):** procesar por *streaming* (`for linea in archivo:`) para soportar archivos mayores que la RAM, conectar `ejecutar_*` a `sys.argv`/`sys.stdin`/`sys.exit`, y comparar con los binarios reales de Unix con un script de equivalencia.
