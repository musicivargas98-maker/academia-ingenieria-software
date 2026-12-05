# Módulo 2 — Sistemas operativos: procesos, planificación, memoria virtual y archivos

**Semanas 5–8 · Referentes:** *OSTEP* (Arpaci-Dusseau; capítulos de virtualización y persistencia), MIT 6.1810 (xv6), CMU 15-213 (caps. 8–9 de *CS:APP*), *The Linux Programming Interface*.
**Laboratorio asociado:** `lab03_procesos_memoria.py` · **Inicio del Proyecto 1** (shell).
**Temas del campus:** *Procesos, hilos y planificación* · *Memoria virtual y sistemas de archivos*.

> **Idea central:** el sistema operativo **virtualiza**. Convierte una CPU en muchas CPU (procesos), una memoria pequeña y compartida en espacios de direcciones privados enormes (memoria virtual) y discos desordenados en archivos y carpetas. Todo lo demás son detalles de cómo hacerlo rápido y de forma segura.

## 1. Qué hace un sistema operativo
- **Abstracciones:** proceso, hilo, archivo, socket, dirección virtual.
- **Gestión de recursos:** reparte CPU, memoria, disco y red entre programas que compiten.
- **Aislamiento y protección:** un programa con errores (o malicioso) no debe tumbar a los demás ni leer su memoria.

### 1.1 Modo usuario y modo kernel
La CPU tiene (al menos) dos niveles de privilegio. Tu código corre en **modo usuario**: no puede acceder directamente al hardware ni a memoria ajena. Para pedir un servicio hace una **llamada al sistema** (*system call*):

```
programa ──► read(fd, buf, n)   (función de libc)
              └─► instrucción `syscall`  ──►  salta al KERNEL (modo privilegiado)
                                               ejecuta, comprueba permisos
                    ◄── `sysret`  ◄──────────  devuelve el resultado
```
- Un *syscall* cuesta cientos de nanosegundos (cambio de modo, posible vaciado de cachés/TLB por mitigaciones). Por eso las bibliotecas **agrupan** E/S en *buffers*: `printf` no hace un `write` por carácter.
- **Interrupciones** (hardware: teclado, disco, red, temporizador), **excepciones** (división por cero, *page fault*) y *traps* (syscalls) son las tres formas de entrar al kernel. La interrupción del **temporizador** es la que permite al SO recuperar la CPU de un proceso que no la suelta (*preemption*).

Verifícalo: `strace -c ls` (Linux/WSL2) cuenta las llamadas al sistema que hizo `ls`.

## 2. Procesos
Un **proceso** es un programa en ejecución. El SO guarda por cada uno un **PCB** (*Process Control Block*): PID, estado, registros guardados, tabla de páginas, descriptores de archivo abiertos, credenciales, directorio de trabajo, señales pendientes…

### 2.1 Espacio de direcciones
```
direcciones altas  ┌──────────────┐
                   │    pila      │ ← crece hacia abajo (marcos de función)
                   │      ↓       │
                   │              │
                   │      ↑       │
                   │    heap      │ ← malloc/new, crece hacia arriba
                   ├──────────────┤
                   │ datos (.data/.bss) │ globales
                   ├──────────────┤
                   │ código (.text)│ solo lectura, ejecutable
direcciones bajas  └──────────────┘
```
### 2.2 Estados
```
 Nuevo ──► LISTO ◄───────── (interrupción de reloj / preempción) ───── EJECUTANDO ──► Terminado
             ▲  └──── (el planificador lo elige) ────────────────────────►│
             │                                                            │ (espera E/S, lock, sleep)
             └────────────────── BLOQUEADO ◄──────────────────────────────┘
```
Los procesos **intensivos en E/S** (editor, servidor) pasan casi todo el tiempo bloqueados y necesitan buena *respuesta*; los **intensivos en CPU** (compilador, render) quieren *rendimiento*. Un buen planificador distingue ambos.

### 2.3 Cambio de contexto (*context switch*)
Guardar los registros del proceso saliente en su PCB, cargar los del entrante, cambiar la tabla de páginas (y posiblemente vaciar la TLB). Es **trabajo puro de sobrecarga** (microsegundos, más el efecto de enfriar las cachés). Un quantum demasiado corto desperdicia CPU en cambios; uno demasiado largo vuelve el sistema poco interactivo.

### 2.4 `fork`, `exec`, `wait` (Unix)
El modelo de Unix separa **crear** un proceso (`fork`: clona al actual) de **cargar un programa** (`exec`: reemplaza la imagen). Esa separación es lo que permite que un shell redirija descriptores *entre* ambos pasos.

```c
// lanzar.c — compilar en Linux/WSL2: gcc -Wall -Wextra -o lanzar lanzar.c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {                              // proceso HIJO
        execlp("ls", "ls", "-l", (char *)NULL);
        perror("execlp");                        // solo se llega aquí si exec falla
        _exit(127);                              // _exit: no vaciar buffers duplicados del padre
    }
    int estado;                                  // proceso PADRE
    if (waitpid(pid, &estado, 0) < 0) { perror("waitpid"); return 1; }
    if (WIFEXITED(estado))        printf("hijo terminó con código %d\n", WEXITSTATUS(estado));
    else if (WIFSIGNALED(estado)) printf("hijo murió por la señal %d\n", WTERMSIG(estado));
    return 0;
}
```
- `fork` devuelve **dos veces**: 0 en el hijo, el PID del hijo en el padre.
- **Copy-on-write (COW):** `fork` no copia la memoria: padre e hijo comparten páginas marcadas de solo lectura; al primer *write* el SO copia **esa página**. Por eso `fork` + `exec` es barato.
- **Zombi:** hijo terminado cuyo padre aún no ha hecho `wait`. Ocupa una entrada de la tabla de procesos. **Huérfano:** hijo cuyo padre murió; lo adopta `init`/`systemd`.
- Windows no tiene `fork`: usa `CreateProcess` (equivalente a fork+exec). En Python: `subprocess.Popen` funciona en todos los sistemas (lo usa el Lab 6) y `os.fork()` solo existe en Unix.

```python
# Solo Linux/macOS/WSL2
import os
pid = os.fork()
if pid == 0:
    print(f"hijo {os.getpid()} (padre {os.getppid()})")
    os._exit(0)
else:
    _, estado = os.waitpid(pid, 0)
    print(f"padre {os.getpid()} esperó al hijo {pid}: código {os.waitstatus_to_exitcode(estado)}")
```

### 2.5 Tuberías (`pipe`) y redirección (`dup2`)
`pipe(fd)` crea un canal con extremo de lectura `fd[0]` y de escritura `fd[1]`. Un shell implementa `ls | wc -l` así:

```c
int fd[2];
if (pipe(fd) < 0) { perror("pipe"); exit(1); }

pid_t p1 = fork();
if (p1 == 0) {                                   // hijo 1: ls
    dup2(fd[1], STDOUT_FILENO);                  // stdout ahora apunta a la tubería
    close(fd[0]); close(fd[1]);                  // ya no necesita los originales
    execlp("ls", "ls", (char *)NULL);
    _exit(127);
}
pid_t p2 = fork();
if (p2 == 0) {                                   // hijo 2: wc -l
    dup2(fd[0], STDIN_FILENO);                   // stdin ahora viene de la tubería
    close(fd[0]); close(fd[1]);
    execlp("wc", "wc", "-l", (char *)NULL);
    _exit(127);
}
close(fd[0]); close(fd[1]);                      // ¡el padre debe cerrar sus copias!
waitpid(p1, NULL, 0);
waitpid(p2, NULL, 0);
```
**La regla que evita el 90 % de los cuelgues:** *cada proceso cierra todos los extremos que no usa.* `wc` solo recibe EOF cuando **todos** los descriptores de escritura de la tubería están cerrados: si el padre conserva `fd[1]`, `wc` espera para siempre.

**Redirección de archivos:** `fd = open("out.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644); dup2(fd, STDOUT_FILENO); close(fd);` justo antes del `exec` (así funcionan `>` y `>>`, con `O_APPEND`).

### 2.6 Señales
Notificaciones asíncronas: `SIGINT` (Ctrl+C), `SIGTERM` (terminar amablemente), `SIGKILL` (no capturable), `SIGSTOP`/`SIGTSTP` (pausar), `SIGCHLD` (un hijo cambió de estado), `SIGSEGV`, `SIGPIPE` (escribir en una tubería sin lectores).
```c
#include <signal.h>
static volatile sig_atomic_t interrumpido = 0;
static void al_interrumpir(int sig) { (void)sig; interrumpido = 1; }   // solo operaciones seguras

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = al_interrumpir;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGINT, &sa, NULL);
    while (!interrumpido) sleep(1);
    puts("limpiando y saliendo");
    return 0;
}
```
Reglas: en un *handler* solo se pueden usar funciones *async-signal-safe* (no `printf`, no `malloc`); lo habitual es **activar una bandera** y manejar el resto en el bucle principal. Un shell debe ignorar `SIGINT` en sí mismo pero dejar que lo reciba el proceso en primer plano.

### 2.7 Hilos
Un **hilo** es un flujo de ejecución dentro de un proceso: comparten código, heap y descriptores, pero cada uno tiene su pila y registros.
| | Proceso | Hilo |
|---|---|---|
| Memoria | aislada | compartida (cuidado con las carreras) |
| Creación/cambio | más costoso | más barato |
| Un fallo | no afecta a otros | puede tumbar todo el proceso |
| Comunicación | pipes, sockets, memoria compartida | memoria directa + sincronización |

**En Python:** el **GIL** (*Global Interpreter Lock*) permite ejecutar bytecode de un solo hilo a la vez en el intérprete estándar, así que los hilos **no aceleran CPU puro**, pero sí E/S (esperan sin el GIL). Para CPU usa `multiprocessing` o extensiones en C; para E/S masiva, `asyncio`. Python 3.13+ incluye una compilación experimental sin GIL (*free-threaded*).

## 3. Planificación de CPU

### 3.1 Métricas (las que calcula el Lab 3)
- **Retorno** (*turnaround*) = fin − llegada.
- **Espera** = retorno − duración (tiempo en la cola de listos).
- **Respuesta** = primer inicio − llegada (lo que percibe el usuario interactivo).
- **Rendimiento** (*throughput*), **utilización** de CPU y **justicia** (*fairness*).

### 3.2 Algoritmos
| Algoritmo | ¿Apropiativo? | Idea | Problema |
|---|---|---|---|
| **FCFS** | no | por orden de llegada | *efecto convoy*: un trabajo largo retrasa a todos |
| **SJF** | no | el más corto primero | necesita conocer la duración; **inanición** de los largos |
| **SRTF** | sí | el de menor tiempo restante | óptimo en retorno promedio; mismos problemas |
| **Round Robin** | sí | turnos de *quantum* q | q pequeño = muchos cambios; q grande = FCFS |
| **Prioridades** | opc. | mayor prioridad primero | inanición → *aging* (subir prioridad con la espera) |
| **MLFQ** | sí | varias colas con reglas de ascenso/descenso | requiere ajustes (y evitar que lo "engañen") |
| **CFS** (Linux) | sí | da CPU proporcional por *vruntime*; árbol rojo-negro | complejo; la justicia depende de los pesos (*nice*) |

**Reglas de MLFQ (OSTEP):** (1) si prioridad(A) > prioridad(B), corre A; (2) si son iguales, RR; (3) un trabajo nuevo entra en la cola más alta; (4) si agota su asignación de tiempo en un nivel, baja; (5) cada cierto tiempo se **sube todo** a la cola superior (evita inanición y cubre los cambios de comportamiento).

### 3.3 Ejemplo resuelto (P1: llegada 0, dur 7 · P2: 2, 4 · P3: 4, 1 · P4: 5, 4)
| Algoritmo | Gantt (proceso: inicio→fin) | Retorno medio | Espera media | Respuesta media |
|---|---|---|---|---|
| FCFS | P1 0-7 · P2 7-11 · P3 11-12 · P4 12-16 | 8,75 | 4,75 | 4,75 |
| SJF | P1 0-7 · P3 7-8 · P2 8-12 · P4 12-16 | 8,00 | 4,00 | 4,00 |
| SRTF | P1 0-2 · P2 2-4 · P3 4-5 · P2 5-7 · P4 7-11 · P1 11-16 | **7,00** | **3,00** | **0,50** |
| RR q=2 | P1 0-2 · P2 2-4 · P1 4-6 · P3 6-7 · P2 7-9 · P4 9-11 · P1 11-13 · P4 13-15 · P1 15-16 | 9,00 | 5,00 | 1,50 |
| RR q=4 | P1 0-4 · P2 4-8 · P3 8-9 · P1 9-12 · P4 12-16 | 8,50 | 4,50 | 3,25 |

Observa: SRTF **minimiza** retorno y espera, pero P1 sufre (retorno 16, espera 9). RR da mejor respuesta que FCFS/SJF a costa de más cambios de contexto. **No existe el planificador perfecto**: es un compromiso entre retorno, respuesta y justicia. Verifica estos números con tu Lab 3 (`round_robin`, `srtf`…): es la mejor prueba de que tu simulador es correcto.

*Convención de RR del lab:* si un proceso llega justo cuando termina un quantum, entra a la cola **antes** que el proceso expulsado.

## 4. Memoria virtual
**Problema:** muchos procesos, una RAM limitada, y cada uno debe creer que tiene todo el espacio y que nadie más lo toca.
**Solución:** cada proceso trabaja con **direcciones virtuales**; la **MMU** (hardware) las traduce a **direcciones físicas** consultando una **tabla de páginas** que mantiene el SO.

### 4.1 Paginación
- Se divide el espacio virtual en **páginas** (4 KiB habitual) y la RAM en **marcos** del mismo tamaño.
- Una dirección virtual = `(número de página, desplazamiento)`: `pagina, offset = divmod(dv, tam_pagina)`.
- La tabla de páginas mapea `página → marco` más bits de control: **presente**, escritura permitida, usuario/kernel, accedida, sucia, ejecutable.
- La dirección física es `marco * tam_pagina + offset`.

*Ejemplo:* páginas de 4096 B, `tabla = {0: 5, 1: 9, 2: 3}`. La dirección virtual `4196` es página 1, offset 100 → marco 9 → física `9·4096 + 100 = 36 964`.

### 4.2 Tablas de varios niveles
Una tabla plana para 48 bits de espacio virtual sería gigantesca. x86-64 usa **4 niveles** (9 + 9 + 9 + 9 bits de índice + 12 de offset = 48 bits) y solo crea las tablas de los rangos que se usan. El Lab 3 implementa la versión de dos niveles: `dv → (i1, i2, offset)`, con `directorio[i1][i2] = marco`. Si falta cualquier nivel → fallo de página.

Ejemplo con 10/10/12 bits: `dv = (1<<22) | (2<<12) | 0xABC` → `i1 = 1`, `i2 = 2`, `offset = 0xABC`.

### 4.3 TLB (*Translation Lookaside Buffer*)
Traducir exige **varios accesos extra a memoria** (uno por nivel). La TLB es una caché pequeña (decenas o cientos de entradas) de traducciones recientes: un acierto hace la traducción casi gratis. Con localidad se alcanzan tasas de acierto > 99 %.
- Al **cambiar un mapeo** hay que invalidar la entrada (si no, la CPU usaría una traducción obsoleta: error grave de corrección y seguridad). El Lab 3 comprueba `mapear`/`desmapear`.
- En un **cambio de contexto** se vacía la TLB o se etiqueta cada entrada con un ASID.
- *Tiempo efectivo de acceso:* `EAT = h·(t_TLB + t_mem) + (1−h)·(t_TLB + n·t_mem + t_mem)` con *n* niveles.

### 4.4 Fallos de página y *demand paging*
Si el bit *presente* es 0, la CPU lanza una excepción → el SO:
1. Comprueba que la dirección es legítima (si no: `SIGSEGV`).
2. Busca un marco libre (o **expulsa** una página víctima; si estaba sucia, la escribe a disco).
3. Lee la página desde el disco/*swap* o el archivo ejecutable (≈ millones de ciclos).
4. Actualiza la tabla y **reintenta** la instrucción.

Gracias al **paginado por demanda**, un programa arranca sin cargar todo su código. Un *page fault* **menor** (la página está en RAM, solo falta mapearla) cuesta microsegundos; uno **mayor** (disco) cuesta milisegundos: 10⁴–10⁶ veces más. Con *COW*, `fork` y las bibliotecas compartidas aprovechan este mecanismo.

### 4.5 Reemplazo de páginas
Con la cadena de referencias `1 2 3 4 1 2 5 1 2 3 4 5`:
| Algoritmo | 3 marcos | 4 marcos |
|---|---|---|
| FIFO | 9 fallos | **10 fallos** |
| LRU | 10 | 8 |
| Óptimo (Belady) | 7 | 6 |

- **FIFO** expulsa la más antigua. Sufre la **anomalía de Belady**: *más* memoria produce *más* fallos (9 → 10).
- **LRU** expulsa la menos recientemente usada; aproxima el óptimo gracias a la localidad. Es un **algoritmo de pila**: nunca empeora al añadir marcos. Implementarlo exacto es caro en hardware, así que los SO usan aproximaciones: **Clock** (algoritmo del reloj con bit de referencia / segunda oportunidad) y variantes.
- **Óptimo:** expulsa la que se usará más tarde; imposible en la práctica, pero es la **cota** con la que comparas.
- **Thrashing:** si la suma de los conjuntos de trabajo supera la RAM, el sistema pasa el tiempo paginando y la CPU queda ociosa. Remedios: menos procesos, más RAM, o *working set* por proceso.

### 4.6 Asignación dinámica de memoria
`malloc`/`free` administran el *heap* con una **lista de huecos libres**:
| Estrategia | Idea | Efecto |
|---|---|---|
| First fit | primer hueco que quepa | rápida; fragmenta el inicio |
| Best fit | el hueco más pequeño que quepa | menos desperdicio inmediato, pero deja **astillas** minúsculas |
| Worst fit | el más grande | deja huecos grandes... que se agotan |

- **Fragmentación externa:** hay memoria libre suficiente, pero no contigua. Métrica del Lab 3: `1 − mayor_hueco / total_libre`. **Interna:** se reserva más de lo pedido (alineación, bloques fijos).
- **Coalescing:** al liberar, **fusiona** con los vecinos libres; sin ello la fragmentación crece sin límite.
- Asignadores reales: **buddy system** (bloques de potencias de 2, fusión rápida), **slab** (cachés de objetos del kernel), `ptmalloc`, `jemalloc`, `mimalloc` (arenas por hilo, clases de tamaño).
- Errores: *double free*, *use-after-free*, fugas; herramientas: `valgrind`, ASan.

## 5. Sistemas de archivos
**Meta:** guardar datos de forma persistente, con nombres jerárquicos, permisos y tolerancia a fallos, sobre un dispositivo de bloques.

### 5.1 Estructura (estilo Unix/ext4)
```
┌───────────┬───────────┬──────────────┬────────────┬──────────────────┐
│ superbloque│ bitmap de │ bitmap de    │ tabla de   │ bloques de datos │
│ (metadatos)│ inodos    │ bloques      │ inodos     │                  │
└───────────┴───────────┴──────────────┴────────────┴──────────────────┘
```
- **Inodo:** metadatos del archivo (tipo, tamaño, propietario, permisos, marcas de tiempo, contador de enlaces) y **dónde están sus bloques** (punteros directos, indirectos o *extents*). El **nombre no está en el inodo**: está en el directorio.
- **Directorio:** un archivo especial: tabla `nombre → número de inodo`.
- **Enlace duro (*hard link*):** otro nombre para el **mismo inodo** (el archivo se borra cuando el contador llega a 0). **Enlace simbólico:** un archivo cuyo contenido es una ruta.
- **Bitmaps:** un bit por inodo/bloque (libre/usado); el Lab 3 asigna "el menor bloque libre".
- **Permisos Unix:** `rwx` para propietario/grupo/otros: `chmod 754 archivo` = `rwxr-xr--`.

El `MiniFS` del Lab 3 implementa estas ideas: inodos con lista de bloques, directorios como mapas, bloques de tamaño fijo y una regla clave —*sobrescribir debe liberar los bloques viejos pero no perder el archivo si no hay espacio*.

### 5.2 Rutas de acceso y rendimiento
- Leer `/home/ana/notas.txt` recorre `/` → `home` → `ana` → `notas.txt`: un inodo y un bloque de directorio por componente. Por eso existe la **caché de páginas** y la **caché de nombres (dentry cache)**.
- El SO **retrasa** las escrituras (*write-back*): `write` devuelve cuando el dato está en la caché de páginas, no en el disco. `fsync(fd)` fuerza la persistencia (las bases de datos lo usan para durabilidad).
- **Fragmentación de archivos:** los *extents* y la asignación retardada la reducen; en SSD importa menos el orden, pero sí el desgaste y el *TRIM*.

### 5.3 Consistencia y *journaling*
Un `write` suele tocar varias estructuras (inodo, bitmap, bloque de datos). Un corte de luz entre medias deja el sistema inconsistente (bloque asignado sin dueño, inodo sin datos…). Soluciones:
- **`fsck`:** revisar todo al arrancar (lento).
- **Journaling** (ext4, NTFS): primero se anota la intención en un **diario** (*journal*), luego se aplica; tras un fallo se *reproduce* o descarta el diario. Modos: *metadata-only* (ordenado) o *datos + metadatos*.
- **Copy-on-write FS** (ZFS, Btrfs, APFS): nunca sobrescriben; crean la versión nueva y cambian el puntero al final (permite *snapshots* baratos).
- **Escritura atómica por renombrado:** escribe a `archivo.tmp`, `fsync`, y `rename("archivo.tmp", "archivo")` (el *rename* es atómico). Es el patrón correcto para guardar configuraciones.

### 5.4 E/S y dispositivos
Los **drivers** ocultan la diversidad de hardware. Técnicas: **polling**, **interrupciones**, **DMA** (el dispositivo copia a memoria sin la CPU) y E/S asíncrona (`io_uring`, IOCP). El **planificador de E/S** reordena peticiones (ascensor) para discos duros; en NVMe pesa poco.

## 6. Laboratorio de este módulo — Lab 3 (`ejercicios/fase_03/lab03_procesos_memoria.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| A. Planificación | `fcfs`, `sjf`, `srtf`, `round_robin`, `metricas`, `promedios` | cada algoritmo y sus métricas; desempates deterministas |
| B. Páginas | `fallos_fifo`, `fallos_lru`, `fallos_optimo` | anomalía de Belady; algoritmos de pila |
| C. Traducción | `MMU` (tabla + TLB LRU), `traducir_dos_niveles` | `divmod`, invalidación de TLB, fallos de página |
| D. Memoria y archivos | `Asignador` (first/best/worst + coalescing), `MiniFS` | fragmentación, inodos y bloques |

**Cómo abordarlo:** (1) empieza por los planificadores y **verifica con el ejemplo de la tabla de arriba**; (2) los reemplazos de páginas con la cadena `1 2 3 4 1 2 5 1 2 3 4 5` (9/10, 10/8, 7/6); (3) la `MMU` con una tabla pequeña dibujada en papel; (4) el asignador con el escenario de huecos del test `preparar`. Los tests de propiedades aleatorias (invariantes del diagrama de Gantt, `SRTF` óptimo, fuzz del heap) te dicen si tu implementación es *correcta en general*, no solo en los ejemplos.

**Proyecto 1 — arranque (semanas 7–8):** empieza el shell en C/Go/Rust: REPL, lectura de línea, `fork`/`exec`/`wait` de un comando simple, y `cd`/`exit`. Usa el parser del Lab 6 como especificación.

## 7. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `fork` en un programa con hilos | Después de `fork` solo es seguro `exec` (otros hilos no existen en el hijo; locks quedan tomados) |
| No cerrar los extremos sobrantes de un `pipe` | Cada proceso cierra lo que no usa; si no, nadie ve EOF |
| Olvidar `waitpid` | Zombis; usa `SIGCHLD` o `waitpid(-1, WNOHANG)` |
| Usar `printf`/`malloc` dentro de un manejador de señales | Bandera `volatile sig_atomic_t` y manejo en el bucle principal |
| Elegir un planificador "por intuición" | Define la métrica (respuesta vs. retorno vs. justicia) y simula |
| Invalidar la TLB solo "a veces" | Todo cambio de mapeo = invalidar (y en SMP, *shootdown* en otros núcleos) |
| Asumir que `write()` ya está en el disco | `fsync` y escrituras atómicas por renombrado |
| Creer que más RAM siempre reduce los fallos | Con FIFO puede empeorar (Belady); usa LRU/Clock |
| Medir la fragmentación solo por "espacio libre total" | Mide el **mayor hueco**; el espacio no contiguo no sirve |
| Tratar hilos y procesos como equivalentes | Aislamiento, coste y modos de fallo distintos: elige a propósito |

## 8. Ejercicios guiados
1. Escribe en C un programa que haga `fork` tres veces: ¿cuántos procesos hay? Dibuja el árbol y confírmalo con `ps --forest`.
2. Implementa en C `ls | wc -l` (la versión con `pipe`/`dup2`). Quita el `close(fd[1])` del padre y observa el cuelgue; explícalo.
3. Implementa `cmd > archivo` y `cmd >> archivo` con `open` + `dup2`.
4. Con `strace -f -e trace=process,execve bash -c 'ls | wc -l'`, identifica los `clone`/`execve` y las tuberías (`pipe2`, `dup2`).
5. A mano y luego con tu Lab 3, calcula el diagrama de Gantt de FCFS, SJF, SRTF y RR (q = 3) para `A(0,8) B(1,4) C(2,9) D(3,5)`. ¿Qué algoritmo minimiza la espera media?
6. Construye una cadena de 12 referencias donde FIFO con 4 marcos falle **más** que con 3 (distinta de la clásica) y compruébala con `fallos_fifo`.
7. Traduce a mano `0x00403ABC` con tabla de dos niveles de 10/10/12 bits y comprueba con `traducir_dos_niveles`.
8. Diseña una secuencia de `malloc`/`free` que deje 40 % de memoria libre pero ningún bloque de 20 bytes disponible (fragmentación externa). Mide `fragmentacion_externa()`.
9. Con `ls -li` y `ln`, crea un enlace duro y uno simbólico; compara números de inodo y el contador de enlaces; borra el original y observa qué sobrevive.
10. (Reto) Añade al `MiniFS` un **journal** simple (lista de operaciones pendientes) y simula un "corte de luz" a mitad de `escribir`; demuestra que la recuperación deja el sistema consistente.

## 9. Preguntas de entrevista técnica
1. ¿Qué ocurre cuando llamas a `fork()`? ¿Qué se comparte y qué se copia? ¿Qué es *copy-on-write*?
2. Diferencia entre un proceso y un hilo. ¿Qué comparten los hilos?
3. ¿Qué es un cambio de contexto y por qué es costoso?
4. Explica cómo un shell ejecuta `cat a.txt | grep x > salida.txt`.
5. ¿Qué es un proceso zombi y cómo se evita? ¿Y un huérfano?
6. Compara FCFS, SJF y Round Robin. ¿Qué es la inanición y cómo se resuelve?
7. ¿Qué es la memoria virtual y qué problemas resuelve? ¿Qué es un *page fault* y qué pasa al ocurrir?
8. ¿Para qué sirve la TLB? ¿Qué ocurre con ella en un cambio de contexto?
9. ¿Qué es *thrashing* y cómo se detecta y mitiga?
10. ¿Qué contiene un inodo? ¿Dónde se guarda el nombre del archivo? ¿Diferencia entre enlace duro y simbólico?
11. ¿Qué es el *journaling* y qué problema resuelve?
12. ¿Por qué `fsync` es necesario para durabilidad? ¿Qué patrón garantiza un reemplazo atómico de un archivo?

## 10. Cierre del módulo
Con el Lab 3 en verde y el esqueleto del shell funcionando, entiendes cómo el SO **multiplica** la máquina. El siguiente paso es lo que pasa cuando varios flujos de ejecución comparten datos: la **concurrencia** y sus fallos más difíciles de reproducir.

**Anterior:** [modulo_01.md](modulo_01.md) · **Siguiente:** [modulo_03.md](modulo_03.md)
