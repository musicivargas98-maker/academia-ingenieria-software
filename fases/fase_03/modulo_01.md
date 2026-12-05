# Módulo 1 — Lógica digital, CPU, jerarquía de memoria y ensamblador

**Semanas 1–4 · Referentes:** Nand2Tetris (parte I), CMU 15-213 / *CS:APP* (caps. 2–6), *Computer Organization and Design* (Patterson & Hennessy), TeachYourselfCS.
**Laboratorios asociados:** `lab01_logica_digital.py` y `lab02_cpu_memoria.py`.
**Temas del campus:** *Lógica digital y CPU* · *Jerarquía de memoria y ensamblador*.

> **Idea central:** un computador es una pila de abstracciones. Cada capa oculta la de abajo (compuerta → ALU → CPU → ensamblador → C → Python). Un ingeniero de sistemas sabe **bajar** una capa cuando la de arriba falla o es lenta.

## 1. De la física al bit
- Un transistor funciona como interruptor controlado por voltaje. Con unos pocos transistores se construyen **compuertas lógicas**.
- Un **bit** es una convención: voltaje alto = 1, bajo = 0. Los bits representan números, texto (UTF-8), colores, instrucciones…
- **NAND es universal:** cualquier función booleana se construye solo con NAND. Es la compuerta que usa el Lab 1.

| Compuerta | Construcción con NAND | Nº de NAND |
|---|---|---|
| NOT a | `NAND(a, a)` | 1 |
| a AND b | `NOT(NAND(a, b))` | 2 |
| a OR b | `NAND(NOT a, NOT b)` (De Morgan) | 3 |
| a XOR b | `n = NAND(a,b)` → `NAND(NAND(a,n), NAND(b,n))` | 4 |

**Leyes de De Morgan:** `NOT(a AND b) = NOT a OR NOT b` y `NOT(a OR b) = NOT a AND NOT b`. Son la herramienta para simplificar circuitos y para razonar con condiciones en el código (`if not (a and b)`).

```python
def nand(a, b): return 0 if (a == 1 and b == 1) else 1
def not_(a):    return nand(a, a)
def and_(a, b): return not_(nand(a, b))
def or_(a, b):  return nand(not_(a), not_(b))
```
**Comprobación exhaustiva:** con *n* entradas hay 2ⁿ combinaciones; para circuitos pequeños se verifica **toda** la tabla de verdad (los tests del Lab 1 lo hacen). Es el equivalente en hardware de la prueba exhaustiva de casos.

## 2. Circuitos combinacionales
La salida depende **solo** de las entradas actuales (sin memoria).

### 2.1 Multiplexor y demultiplexor
`mux(a, b, sel) = (a AND NOT sel) OR (b AND sel)`: elige una de dos entradas. Es el `if` del hardware: la ALU y la CPU son, en gran parte, muxes que enrutan datos. El `dmux` hace lo inverso (reparte una entrada hacia una de dos salidas).

### 2.2 Aritmética
- **Semisumador:** `suma = a XOR b`, `acarreo = a AND b`.
- **Sumador completo (full adder):** suma tres bits (a, b y el acarreo de entrada): dos semisumadores y un OR.
- **Sumador de propagación (*ripple-carry*)** de n bits: encadena n sumadores completos; el acarreo "viaja" de derecha a izquierda. Latencia O(n). Los procesadores reales usan *carry-lookahead* para calcular los acarreos en paralelo (O(log n)).

### 2.3 Complemento a dos
Representación de enteros con signo en n bits: el bit más significativo pesa `-2ⁿ⁻¹`.
| Bits (4) | Valor |
|---|---|
| `0111` | +7 |
| `0001` | +1 |
| `1111` | −1 |
| `1000` | −8 (el mínimo; **no tiene opuesto positivo**) |

- **Negar:** invertir todos los bits y sumar 1 (`-x = ~x + 1`).
- **Restar** es sumar el opuesto: la ALU no necesita un restador.
- **Desbordamiento (overflow):** `127 + 1` en 8 bits da `-128`. Sucede en silencio en C y en el hardware; en Python los enteros son de precisión arbitraria, por eso el Lab 2 define `envolver16` para simularlo.
- **Rango:** n bits con signo → `[-2ⁿ⁻¹, 2ⁿ⁻¹ − 1]`. El valor absoluto de `INT_MIN` no cabe: `abs(INT_MIN)` es un clásico *bug* de seguridad.

### 2.4 La ALU
La **Unidad Aritmético-Lógica** recibe dos operandos y unos bits de control, y produce un resultado y *banderas*. La ALU de Nand2Tetris (la del Lab 1) usa 6 bits de control:

| Paso | Control | Efecto |
|---|---|---|
| 1 | `zx` | pone x a 0 |
| 2 | `nx` | niega x (bit a bit) |
| 3 | `zy` | pone y a 0 |
| 4 | `ny` | niega y |
| 5 | `f` | `f=1` → `x + y`; `f=0` → `x AND y` |
| 6 | `no` | niega la salida |

Con eso se obtienen **18 funciones** (`0`, `1`, `-1`, `x`, `y`, `!x`, `-x`, `x+1`, `x-1`, `x+y`, `x-y`, `y-x`, `x&y`, `x|y`…) con muy poco hardware. Las banderas `zr` (salida = 0) y `ng` (salida < 0) alimentan los **saltos condicionales**.

**Ejemplo guiado — cómo se obtiene `x - y`:** `x - y = !(!x + y)`. Con `nx=1` se calcula `!x`, con `f=1` se suma `y`, y con `no=1` se niega el resultado. Por eso los bits de control de `x-y` son `zx=0 nx=1 zy=0 ny=0 f=1 no=1`. Verifícalo con números pequeños en el Lab 1.

## 3. Lógica secuencial: el tiempo entra en escena
Un circuito combinacional no recuerda nada. Para **memoria** hace falta un elemento con estado.
- **Reloj:** señal periódica que sincroniza el sistema. Una CPU a 3 GHz tiene 3·10⁹ ciclos por segundo (≈ 0,33 ns por ciclo).
- **Flip-flop D (DFF):** en cada flanco de reloj guarda su entrada; durante el ciclo muestra el valor guardado en el flanco anterior. Es el ladrillo de toda la memoria.
- **Registro:** n DFF con una señal de **carga** (`load`): si `load=1` guarda la entrada; si no, conserva.
- **RAM:** una matriz de registros con un decodificador de dirección.
- **Contador de programa (PC):** registro que apunta a la siguiente instrucción: `reset > load > inc > mantener`.

El Lab 1 modela esto con `tick()`: lo que *lees* en un ciclo es lo que se guardó antes; lo que *escribes* se ve en el siguiente. Si te equivocas con esa regla, tus programas "ven el futuro".

## 4. Arquitectura de Von Neumann y el ciclo de instrucción
```
          ┌───────────┐   bus de direcciones    ┌────────────────┐
          │    CPU    │ ──────────────────────► │    MEMORIA     │
          │ ALU · REG │ ◄────── bus de datos ──►│ programa+datos │
          │ PC · IR   │ ───── control (R/W) ──► └────────────────┘
          └───────────┘
```
**Ciclo fetch-decode-execute:**
1. **Fetch:** leer la instrucción en la dirección `PC`; `PC ← PC + 1`.
2. **Decode:** la unidad de control interpreta el *opcode* y los operandos.
3. **Execute:** la ALU opera, se accede a memoria o se modifica `PC` (salto).
4. **Write-back:** guardar el resultado en un registro o en memoria.

Programa y datos viven en la **misma memoria**: por eso un programa es "solo datos" (se puede cargar, copiar y —peligrosamente— sobrescribir). Es la raíz de los *buffer overflows* (§7) y de los compiladores JIT.

**Ley de Amdahl:** si una fracción *p* del tiempo se acelera *s* veces, la aceleración total es `1 / ((1 − p) + p/s)`. Con p = 0,9 y s = ∞ el límite es 10×. Optimiza **lo que domina**, y mide primero.

### 4.1 Rendimiento: pipeline, riesgos y saltos
- **Pipelining:** como una línea de montaje, varias instrucciones se solapan en distintas etapas (IF, ID, EX, MEM, WB). Idealmente CPI = 1.
- **Riesgos (*hazards*):** de **datos** (la instrucción siguiente necesita un resultado aún no calculado → *forwarding* o burbujas), **de control** (un salto condicional: no sabes qué instrucción sigue) y **estructurales** (dos etapas piden el mismo recurso).
- **Predicción de saltos:** el procesador *adivina* el resultado y ejecuta especulativamente; si falla, descarta ~15–20 ciclos. Por eso procesar un arreglo **ordenado** con un `if` interno puede ser mucho más rápido que uno desordenado.
- **Superescalar, fuera de orden y SIMD:** varias unidades de ejecución, reordenamiento dinámico y operaciones vectoriales. Todo esto explica por qué "contar instrucciones" no predice el tiempo.
- **Especulación y seguridad:** las vulnerabilidades **Spectre/Meltdown** nacieron de efectos secundarios (en la caché) de la ejecución especulativa. Moraleja: las optimizaciones de hardware también amplían la superficie de ataque.

## 5. Jerarquía de memoria y cachés
Ninguna memoria es a la vez rápida, grande y barata, así que se apilan:

| Nivel | Tamaño típico | Latencia aprox. | Equivalente humano (1 ns = 1 s) |
|---|---|---|---|
| Registros | ~1 KB | 0,3 ns | un parpadeo |
| Caché L1 | 32–64 KB | 1 ns | 1 s |
| Caché L2 | 256 KB–1 MB | 4 ns | 4 s |
| Caché L3 | 8–64 MB | 15 ns | 15 s |
| RAM (DRAM) | 8–64 GB | 80–100 ns | ≈ 1,5 min |
| SSD NVMe | 0,5–4 TB | 20–100 µs | horas |
| Disco duro | 1–20 TB | 5–10 ms | meses |
| Red (otro continente) | — | 100–200 ms | años |

*(Órdenes de magnitud; mide siempre en tu máquina.)*

### 5.1 Localidad
Los programas reales tienen **localidad**, que es lo que hace funcionar las cachés:
- **Temporal:** lo que usaste hace poco, lo volverás a usar (variables de un bucle).
- **Espacial:** si usas la dirección *X*, pronto usarás *X+1* (recorrer un arreglo). Por eso la caché trae **líneas** de 64 bytes completas.

### 5.2 Cómo funciona una caché
La dirección se parte en tres campos: `[ etiqueta | índice | offset ]`.
- **offset** (log₂ del tamaño de línea): byte dentro de la línea.
- **índice** (log₂ del número de conjuntos): en qué conjunto buscar.
- **etiqueta:** identifica de qué bloque de memoria se trata.

| Organización | Vías | Pro | Contra |
|---|---|---|---|
| Correspondencia directa | 1 | simple, rápida | fallos por **conflicto** (dos bloques pelean por el mismo lugar) |
| Asociativa por conjuntos | 2–16 | equilibrio (la más usada) | más comparadores |
| Totalmente asociativa | todas | sin conflictos | cara; solo en TLB y cachés pequeñas |

**Tipos de fallo (las "3 C"):** *compulsorio* (primer acceso), *capacidad* (el conjunto de trabajo no cabe) y *conflicto* (mala asociatividad). **Reemplazo:** LRU (o aproximaciones). **Escritura:** *write-through* (escribe también en memoria) vs. *write-back* (marca "sucia" y escribe al expulsar).

**Tiempo medio de acceso:** `AMAT = tiempo_acierto + tasa_fallos × penalización`. Con acierto de 1 ns, 5 % de fallos y 100 ns de penalización: `1 + 0,05 × 100 = 6 ns`. Reducir la tasa de fallos del 5 % al 2 % baja AMAT a 3 ns: el doble de rendimiento sin tocar el reloj.

### 5.3 Experimento: filas vs. columnas
El Lab 2 simula una matriz de 64×64 enteros de 4 B con una caché de 8 conjuntos × 2 vías × 64 B. Por filas hay **256 fallos** (1 por línea de 16 elementos) y por columnas **4 096** (cada acceso cae en otra línea). Reprodúcelo en C con medición real:

```c
// matriz.c — compilar: gcc -O1 -o matriz matriz.c && ./matriz
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define N 4096
static int m[N][N];

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    long suma = 0;
    double t0 = ahora();
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) suma += m[i][j];      // por filas
    double t1 = ahora();
    for (int j = 0; j < N; j++)
        for (int i = 0; i < N; i++) suma += m[i][j];      // por columnas
    double t2 = ahora();
    printf("filas: %.3f s | columnas: %.3f s | (suma=%ld)\n", t1 - t0, t2 - t1, suma);
    return 0;
}
```
Espera que "columnas" sea entre 3× y 20× más lento según tu CPU. **Es el mismo algoritmo, la misma complejidad O(n²)**: la diferencia es 100 % jerarquía de memoria. Anota tus tiempos en el Cuaderno Técnico. *(Usa `-O1` y no `-O3`: un optimizador agresivo puede intercambiar los bucles y esconder el efecto.)*

**Consecuencias en código real:** recorrer matrices en el orden de almacenamiento; preferir arreglos contiguos a listas enlazadas de nodos dispersos; *structs of arrays* vs. *arrays of structs*; evitar el *false sharing* (§Módulo 3).

## 6. Ensamblador x86-64
Un compilador traduce C a instrucciones de la CPU; leer ensamblador te permite ver lo que *realmente* pasa. Usaremos la sintaxis Intel (`gcc -S -masm=intel`).

### 6.1 Registros (x86-64)
| Registro | Uso por convención |
|---|---|
| `rax` | valor de retorno |
| `rdi, rsi, rdx, rcx, r8, r9` | 1.º a 6.º argumento entero/puntero (System V AMD64: Linux, macOS) |
| `rbx, rbp, r12–r15` | *callee-saved* (la función que los usa debe restaurarlos) |
| `rsp` | puntero de pila (stack pointer) |
| `rbp` | puntero de marco (frame pointer) |
| `rip` | contador de programa |
| `eax, ax, al` | partes de `rax` (32, 16 y 8 bits) |

*(En Windows nativo la convención de llamadas es otra: `rcx, rdx, r8, r9`. Los ejemplos de este módulo son de Linux/WSL2.)*

### 6.2 Instrucciones esenciales
| Instrucción | Significado |
|---|---|
| `mov rax, rbx` / `mov rax, [rbp-8]` / `mov [rbp-8], rax` | copiar (registro, memoria, inmediato) |
| `add / sub / imul rax, rbx` | aritmética |
| `lea rax, [rdi+rsi*4]` | calcular una **dirección** sin leer memoria (también sirve de suma rápida) |
| `cmp rax, rbx` + `je/jne/jl/jg/jle/jge etiqueta` | comparar y saltar según banderas |
| `push rax` / `pop rax` | `rsp -= 8; [rsp] = rax` / lo inverso |
| `call f` / `ret` | empuja la dirección de retorno y salta / la saca |

### 6.3 De C a ensamblador
```c
long suma(long a, long b) { return a + b; }
```
Con `gcc -O0 -S -masm=intel` (sin optimizar) verás algo como:
```asm
suma:
    push    rbp                     ; guarda el frame pointer del llamador
    mov     rbp, rsp                ; nuevo marco
    mov     QWORD PTR [rbp-8], rdi  ; a  (1.er argumento en rdi) a la pila
    mov     QWORD PTR [rbp-16], rsi ; b  (2.º argumento en rsi)
    mov     rdx, QWORD PTR [rbp-8]
    mov     rax, QWORD PTR [rbp-16]
    add     rax, rdx                ; rax = a + b
    pop     rbp
    ret                             ; el resultado queda en rax
```
Con `-O2` el compilador lo reduce a `lea rax, [rdi+rsi]` seguido de `ret`: **dos instrucciones**. Moraleja: no "optimices a mano" lo que el compilador ya hace; mide y mira el ensamblador (también en <https://godbolt.org>).

### 6.4 La pila y los *stack frames*
La pila crece hacia direcciones **menores**. Cada llamada crea un marco:
```
direcciones altas
 ┌────────────────────┐
 │ argumentos extra   │  (si hay más de 6)
 ├────────────────────┤
 │ dirección retorno  │ ◄── la empuja `call`
 ├────────────────────┤
 │ rbp guardado       │ ◄── rbp apunta aquí
 ├────────────────────┤
 │ variables locales  │
 │ (buffers, etc.)    │
 └────────────────────┘ ◄── rsp
direcciones bajas
```
La CPU de juguete del Lab 2 reproduce exactamente este mecanismo: `CALL` empuja `pc+1`, `RET` lo recupera, y el factorial recursivo guarda `R0` con `PUSH` antes de cada llamada. Si entiendes ese programa, entiendes la recursión *por dentro* (y por qué una recursión infinita termina en *stack overflow*).

### 6.5 Mini ejercicio de traza
Programa del Lab 2:
```
        MOV R0, 3
        CALL doble
        PRINT R0        ; imprime 6
        HALT
doble:  ADD R0, R0
        RET
```
Dibuja `pc`, `R0`, `R7 (SP)` y la memoria de la pila **después de cada instrucción**. Luego ejecútalo en tu CPU y compara.

## 7. Memoria, punteros y *buffer overflow*
En C no hay comprobación de límites. Si escribes más allá de un arreglo, sobrescribes lo que está al lado: variables, el `rbp` guardado y la **dirección de retorno**.

```c
// vulnerable.c — SOLO para estudiar en tu propia máquina o en un laboratorio
#include <stdio.h>
#include <string.h>

void saludar(const char *nombre) {
    char buf[16];
    strcpy(buf, nombre);          // ¡sin comprobar el tamaño!
    printf("Hola, %s\n", buf);
}

int main(int argc, char **argv) {
    if (argc > 1) saludar(argv[1]);
    return 0;
}
```
- Con `./vulnerable AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA` (más de ~24 bytes) el programa suele terminar con *segmentation fault* porque la dirección de retorno quedó en `0x4141414141414141`.
- Observa el efecto con `gdb`: `run $(python3 -c "print('A'*40)")` y luego `info registers rip` / `bt`.
- **Defensas de plataforma** (actívalas siempre): **canarios de pila** (`-fstack-protector-strong`: un valor secreto antes de la dirección de retorno que se comprueba al salir), **NX/DEP** (la pila no es ejecutable), **ASLR** (direcciones aleatorias en cada ejecución), **PIE/RELRO** y *fortify source*.
- **La defensa real es el código:** usa `strncpy`/`snprintf`/`fgets` con tamaños, valida longitudes, usa lenguajes con comprobación de límites (Rust, Go, Python) para código expuesto a la red. Cerca del 70 % de las vulnerabilidades graves en proyectos grandes en C/C++ son de **seguridad de memoria**.
- **Otras fallas de memoria:** *use-after-free*, *double free*, fugas, lectura fuera de límites (Heartbleed). Herramientas: `valgrind`, `-fsanitize=address,undefined`.

```bash
gcc -g -fsanitize=address,undefined -o vuln vulnerable.c && ./vuln AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
# AddressSanitizer muestra exactamente en qué línea se desbordó el buffer
```

## 8. Laboratorios de este módulo

### Lab 1 — Lógica digital (`ejercicios/fase_03/lab01_logica_digital.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| Compuertas | `not_`, `and_`, `or_`, `xor_`, `mux`, `dmux` solo con `nand` | universalidad de NAND, De Morgan |
| Buses | `a_bits`, `de_bits`, operaciones bit a bit | complemento a dos |
| Aritmética | `half_adder`, `full_adder`, `sumar_bus`, `negar_bus`, `restar_bus` | acarreo y desbordamiento |
| ALU | `alu` con 6 bits de control, banderas `zr`/`ng` | cómo 6 bits eligen 18 funciones |
| Secuencial | `Registro`, `Contador`, `RAM` | el estado y el reloj (`tick`) |

**Cómo abordarlo:** construye en el orden del archivo; cada función se apoya en las anteriores. Si un test de la ALU falla, imprime los bits de `x` e `y` **después de cada paso** (zx, nx, zy, ny, f, no).

### Lab 2 — CPU y caché (`ejercicios/fase_03/lab02_cpu_memoria.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| Ensamblador | `ensamblar` (etiquetas, comentarios, validación) | análisis de dos pasadas |
| CPU | `CPU.paso`, `ejecutar`, `PUSH/POP/CALL/RET`, banderas | ciclo fetch-decode-execute, pila |
| Caché | `descomponer_direccion`, `Cache` LRU | etiqueta/índice/offset |
| Localidad | `fallos_recorrido_matriz` | filas vs. columnas |

Ejecuta: `python ejercicios/fase_03/verificar_fase_03.py` desde la raíz del proyecto, o `python -m unittest test_lab02_cpu_memoria -v` dentro de la carpeta del lab.

**Extensión opcional (recomendada):** añade a tu CPU una instrucción `DIV`/`MOD`, un registro `R6` como *frame pointer* y escribe en tu ensamblador **fibonacci recursivo** y **búsqueda binaria** sobre un arreglo en memoria. Es la mejor forma de ver que "un lenguaje de alto nivel es azúcar sobre esto".

## 9. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Creer que `a + b` en C no puede desbordarse | El desbordamiento con signo es *comportamiento indefinido* en C; valida rangos o usa tipos más anchos / aritmética comprobada |
| Comparar enteros con y sin signo (`-1 < 1u` es falso) | Activa `-Wall -Wextra -Wsign-compare` y trata los *warnings* como errores |
| Optimizar un bucle sin medir | Perfila (`perf`, `time`); el cuello suele ser memoria, no la aritmética |
| Recorrer matrices en el orden "natural" matemático | Recorre en el orden de almacenamiento (row-major en C/Python) |
| Confundir `tick()` con "ver el valor nuevo ya" | En lógica secuencial lo escrito se ve en el **siguiente** ciclo |
| Escribir en el buffer sin comprobar el tamaño | Funciones con límite, ASan y revisión de código |
| Memorizar el ensamblador | Aprende el *modelo* (registros, pila, saltos); la sintaxis se consulta |
| Suponer que los benchmarks de una máquina valen para otra | Mide en el hardware de destino, con varias repeticiones y percentiles |

## 10. Ejercicios guiados
1. Construye a mano la tabla de verdad de `XOR` solo con NAND y verifica el circuito con el Lab 1.
2. Calcula en complemento a dos de 8 bits: `100 + 50`, `-100 - 50`, `127 + 1` y `-128 - 1`. ¿Cuáles desbordan? ¿Cómo se detecta el desbordamiento mirando los bits de signo?
3. Demuestra con la ALU que `x - y = !(!x + y)` para 5 pares de valores.
4. Para una caché directa de 4 conjuntos y línea de 16 B, calcula a mano `(etiqueta, índice, offset)` de las direcciones `0, 4, 16, 64, 68, 128` y la secuencia de aciertos/fallos de `0, 64, 0, 64`. Confírmalo con tu `Cache`.
5. Escribe en ensamblador del Lab 2 un programa que sume los números del 1 al 100 y otro que encuentre el máximo de un arreglo en memoria.
6. Mide en tu máquina el experimento de filas vs. columnas en C con N = 1024, 2048 y 4096. Grafica cociente columnas/filas vs. N y explica el cambio al superar el tamaño de L2/L3.
7. Compila `suma` con `-O0` y `-O2` y compara el ensamblador (o usa Godbolt). ¿Qué hizo el compilador con la pila?
8. Provoca el desbordamiento de `vulnerable.c`, observa el `segfault` en `gdb`, recompila con `-fstack-protector-strong` y con `-fsanitize=address` y describe cómo cambia el mensaje.
9. (Reto) Modifica el simulador de caché para soportar **escritura write-back** con bit sucio y cuenta las escrituras a memoria de un recorrido.

## 11. Preguntas de entrevista técnica
1. ¿Qué es el complemento a dos y por qué lo usan los computadores? ¿Cuál es el rango de un `int8_t`?
2. ¿Por qué recorrer una matriz por columnas puede ser mucho más lento que por filas, si la complejidad es la misma?
3. Explica la diferencia entre caché directa y asociativa por conjuntos. ¿Qué es un fallo por conflicto?
4. ¿Qué ocurre en la pila cuando una función llama a otra? ¿Qué guarda cada marco?
5. ¿Qué es un *buffer overflow* y qué mitigaciones existen? ¿Por qué no bastan las mitigaciones?
6. ¿Qué es la predicción de saltos? ¿Por qué un `if` impredecible dentro de un bucle puede ser caro?
7. ¿Qué es el *pipelining* y qué tipos de riesgos existen?
8. ¿Qué dice la ley de Amdahl y qué implica para decidir qué optimizar?
9. ¿Por qué la resta no necesita un circuito propio en la ALU?
10. ¿Qué diferencia hay entre una caché *write-through* y una *write-back*?

## 12. Cierre del módulo
Con los Labs 1 y 2 en verde, puedes explicar **qué hace la máquina** cuando ejecutas una línea de código. Marca los dos temas del campus (*Lógica digital y CPU* y *Jerarquía de memoria y ensamblador*) y continúa con el sistema operativo, que es el programa que reparte esa máquina entre muchos programas a la vez.

**Siguiente:** [modulo_02.md](modulo_02.md) · **Fase:** [README_FASE.md](README_FASE.md)
