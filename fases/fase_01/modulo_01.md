# Módulo 1 — Lógica, binario y modelo de memoria

**Semanas 1–2 · Referentes:** CS50x (Week 0, 2, 4), *Code* de Petzold (cap. 1–16 opcional), MIT 6.042J (lógica, solo la parte básica).
**Laboratorio asociado:** `ejercicios/fase_01/lab01_binario.py`

## 1. Por qué importa
Todo programa es una transformación de bits. Si no entiendes cómo se representan los datos, los bugs de desbordamiento, codificación y precisión se vuelven misteriosos. Este módulo te da el "modelo mental de la máquina" que usarás en todas las fases.

## 2. Lógica computacional

### 2.1 Operadores booleanos
| A | B | A AND B | A OR B | A XOR B | NOT A |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 1 |
| 0 | 1 | 0 | 1 | 1 | 1 |
| 1 | 0 | 0 | 1 | 1 | 0 |
| 1 | 1 | 1 | 1 | 0 | 0 |

### 2.2 Leyes de De Morgan
```
NOT (A AND B)  ==  (NOT A) OR  (NOT B)
NOT (A OR  B)  ==  (NOT A) AND (NOT B)
```
```python
def puede_entrar(edad, tiene_entrada, vip):
    # Quién NO puede entrar: menor de edad o sin entrada (y no vip)
    return not ((edad < 18 or not tiene_entrada) and not vip)

# Simplificación con De Morgan
def puede_entrar_v2(edad, tiene_entrada, vip):
    return vip or (edad >= 18 and tiene_entrada)

assert all(
    puede_entrar(e, t, v) == puede_entrar_v2(e, t, v)
    for e in (10, 20) for t in (True, False) for v in (True, False)
)
```

### 2.3 Cortocircuito
`A and B` no evalúa `B` si `A` es falso. Úsalo con criterio:
```python
if usuario is not None and usuario.activo:   # seguro: no falla con None
    ...
```

## 3. Sistemas numéricos

### 3.1 Binario y hexadecimal
```
Decimal 202 → binario: 202 = 128+64+8+2 → 1100 1010 → hex: CA
Posición:   128  64  32  16   8   4   2   1
Bits:         1   1   0   0   1   0   1   0
```
Algoritmo de conversión decimal → binario (divisiones sucesivas):
```
202 ÷ 2 = 101 resto 0
101 ÷ 2 =  50 resto 1
 50 ÷ 2 =  25 resto 0
 25 ÷ 2 =  12 resto 1
 12 ÷ 2 =   6 resto 0
  6 ÷ 2 =   3 resto 0
  3 ÷ 2 =   1 resto 1
  1 ÷ 2 =   0 resto 1       → leer de abajo hacia arriba: 11001010
```
```python
def a_binario(n):
    if n == 0:
        return "0"
    bits = []
    while n > 0:
        bits.append(str(n % 2))
        n //= 2
    return "".join(reversed(bits))

print(a_binario(202))        # 11001010
print(bin(202), hex(202))    # 0b11001010 0xca
print(int("11001010", 2))    # 202
```
**Hex** agrupa 4 bits por dígito: `1100 1010` → `C A`. Por eso se usa en colores (`#FF8800`), direcciones de memoria y volcados.

### 3.2 Enteros con signo: complemento a dos
En 8 bits: rango −128…127. Para negar: invertir bits y sumar 1.
```
  5  = 0000 0101
 ~5  = 1111 1010
 +1  = 1111 1011  = -5
```
Ventaja: la suma funciona igual para positivos y negativos, el hardware no necesita restar aparte.
**Overflow:** `127 + 1` en 8 bits da `-128`. Python usa enteros de precisión arbitraria (no hay overflow), C/Java/Go sí.

### 3.3 Operaciones a nivel de bit
```python
x = 0b1010
x & 0b0110   # AND  → 0b0010
x | 0b0110   # OR   → 0b1110
x ^ 0b0110   # XOR  → 0b1100
x << 1       # ×2   → 0b10100
x >> 1       # ÷2   → 0b0101
(x >> 1) & 1 # bit número 1
x & (x - 1)  # apaga el bit 1 menos significativo (truco de Kernighan)
```
Uso real: permisos Unix (`rwx` = 3 bits), flags, máscaras de red, bitsets.

### 3.4 Punto flotante (IEEE 754)
```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
>>> import math; math.isclose(0.1 + 0.2, 0.3)
True
```
`0.1` no tiene representación binaria exacta (como 1/3 en decimal). **Regla de ingeniería:** nunca compares floats con `==`; nunca uses floats para dinero (usa enteros en centavos o `decimal.Decimal`).

## 4. Texto: ASCII, Unicode y UTF-8
- **ASCII:** 7 bits, 128 símbolos.
- **Unicode:** catálogo de *code points* (`U+00E1` = á, `U+1F600` = 😀).
- **UTF-8:** codificación de longitud variable (1–4 bytes), compatible con ASCII.
```python
s = "añ😀"
print(len(s))                  # 3 caracteres (code points)
print(len(s.encode("utf-8")))  # 7 bytes: 1 + 2 + 4
print(s.encode("utf-8"))       # b'a\xc3\xb1\xf0\x9f\x98\x80'
print(ord("A"), chr(97))       # 65 a
```
**Error común:** abrir archivos sin `encoding="utf-8"` en Windows (por defecto puede ser cp1252).

## 5. Modelo de memoria: stack vs. heap

```
        Direcciones altas
   ┌────────────────────────┐
   │        STACK           │  ← variables locales, marcos de llamadas
   │   (crece hacia abajo)  │     rápido, tamaño limitado, LIFO
   │            ↓           │
   │                        │
   │            ↑           │
   │   (crece hacia arriba) │
   │         HEAP           │  ← objetos de vida dinámica
   ├────────────────────────┤     más lento, gestionado (GC) o manual (malloc/free)
   │   Datos globales/BSS   │
   ├────────────────────────┤
   │   Código (texto)       │
   └────────────────────────┘
        Direcciones bajas
```
### 5.1 En Python: nombres → referencias → objetos
```python
a = [1, 2, 3]
b = a            # b y a apuntan al MISMO objeto en el heap
b.append(4)
print(a)         # [1, 2, 3, 4]  ← sorpresa para principiantes

c = a.copy()     # copia superficial (nuevo objeto, mismos elementos)
```
Diagrama:
```
STACK (marco del módulo)         HEAP
 a ─────────────┐
                ├──────────►  [1, 2, 3, 4]
 b ─────────────┘
 c ───────────────────────►  [1, 2, 3, 4]   (otro objeto)
```
### 5.2 Mutabilidad
| Inmutables | Mutables |
|---|---|
| `int`, `float`, `str`, `tuple`, `frozenset`, `bytes` | `list`, `dict`, `set`, objetos de clases propias |

**Trampa clásica:** argumento por defecto mutable.
```python
def agregar(x, lista=[]):      # ❌ la lista se crea UNA vez
    lista.append(x)
    return lista

agregar(1); agregar(2)         # [1, 2] en la segunda llamada

def agregar_ok(x, lista=None): # ✅
    if lista is None:
        lista = []
    lista.append(x)
    return lista
```
### 5.3 Copia superficial vs. profunda
```python
import copy
m = [[1, 2], [3, 4]]
s = m.copy();         s[0].append(99)   # m también cambia: sublista compartida
d = copy.deepcopy(m); d[0].append(77)   # m intacto
```
### 5.4 El stack en acción: una pila de llamadas
```python
def a(): return b() + 1
def b(): return c() + 1
def c(): return 1
a()
```
```
 c()  ◄── marco superior (se ejecuta)
 b()
 a()
 <module>
```
Recursión infinita ⇒ **stack overflow** (`RecursionError` en Python, límite ≈ 1000).

### 5.5 Mirar la memoria con Python
```python
x = 10; y = 10
print(id(x) == id(y))     # True (enteros pequeños internados)
print(x is y)             # identidad ≠ igualdad
import sys; print(sys.getsizeof([]), sys.getsizeof([1,2,3]))
```
`==` compara valor; `is` compara identidad. Usa `is` solo con `None`/singletons.

## 6. Un vistazo a C (solo lectura)
```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int local = 5;                         // stack
    int *dinamico = malloc(sizeof(int));   // heap
    *dinamico = 42;
    printf("%d %d\n", local, *dinamico);
    free(dinamico);                        // si olvidas esto: fuga de memoria
    return 0;
}
```
Lo que te enseña C: **tú** gestionas el heap; punteros = direcciones; fallos típicos: *use-after-free*, *buffer overflow*, fugas. Python lo hace por ti con conteo de referencias + GC.

## 7. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `if x == True:` | `if x:` (y entender truthiness: `[]`, `0`, `""`, `None` son falsos) |
| Comparar floats con `==` | `math.isclose` o enteros/`Decimal` |
| `b = a` "para copiar" una lista | `list(a)`, `a.copy()` o `copy.deepcopy(a)` según profundidad |
| `def f(x, acc=[])` | `acc=None` y crearla dentro |
| `len(texto)` = bytes | `len(texto.encode())` son bytes; `len(texto)` son code points |
| Usar `is` para comparar números/strings | `==` para valores; `is` para `None` |
| Ignorar la codificación al abrir archivos | `open(p, encoding="utf-8")` siempre |

## 8. Ejercicios guiados (hazlos antes del laboratorio)
1. Convierte a mano 173, 255 y 1000 a binario y hexadecimal. Verifica con `bin()`/`hex()`.
2. Escribe la tabla de verdad de `(A and not B) or (not A and B)`. ¿Qué operador es?
3. Calcula en complemento a dos (8 bits) el patrón de −37.
4. Predice la salida: `a = "hi"; b = a; b += "!"; print(a)`. ¿Y con listas y `+=`/`append`?
5. Dibuja el diagrama stack/heap de `x = [1,2]; y = [x, x]; y[0].append(3)`.

## 9. Preguntas de entrevista técnica
1. ¿Por qué `0.1 + 0.2 != 0.3`? ¿Cómo manejarías dinero?
2. Diferencia entre stack y heap. ¿Qué ocurre en una recursión sin caso base?
3. ¿Cómo comprobarías si un entero es potencia de 2 sin bucles? (`n > 0 and n & (n-1) == 0`)
4. ¿Qué imprime `a = [1,2,3]; b = a; b += [4]; print(a)`? ¿Y `b = b + [5]; print(a)`?
5. ¿Cuántos bytes ocupa "é" en UTF-8? ¿Y en UTF-16?
6. ¿Qué es el complemento a dos y por qué se usa?
7. Explica `==` vs. `is`.
8. ¿Por qué es peligroso un argumento por defecto mutable?

## 10. Autoevaluación (Feynman)
Explica en 5 líneas, sin jerga, "por qué la computadora usa binario" y "qué pasa en memoria cuando haces `b = a`". Si dudas, relee la sección correspondiente.

**Siguiente:** [modulo_02.md](modulo_02.md)
