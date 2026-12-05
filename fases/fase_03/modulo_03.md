# Módulo 3 — Concurrencia y diagnóstico de sistemas

**Semanas 9–10 · Referentes:** *OSTEP* (parte de concurrencia), MIT 6.1810 (locks y *sleep/wakeup* en xv6), CMU 15-213 (caps. 12–13 de *CS:APP*), *The Little Book of Semaphores* (Downey), man pages de Linux.
**Laboratorio asociado:** `lab04_concurrencia.py` · **Proyecto 1:** MVP del shell.
**Temas del campus:** *Concurrencia: mutex, semáforos y deadlocks* · *Diagnóstico de sistemas: Linux, strace, Wireshark*.

> **Idea central:** el código concurrente falla de forma **no determinista**: pasa mil veces y falla la mil uno. No se depura "probando"; se **razona** con invariantes y se usan herramientas que *fuerzan* los intercalados malos.

## 1. Por qué es difícil
- **Concurrencia** (varias tareas progresan solapadas) ≠ **paralelismo** (varias se ejecutan a la vez en distintos núcleos). Puedes tener concurrencia con un solo núcleo (el SO intercala).
- Los hilos pueden ser interrumpidos **en cualquier instrucción** y compartir memoria. Un `contador += 1` son tres pasos (leer, sumar, escribir): si dos hilos los intercalan, se **pierde una actualización**.

### 1.1 Demostración de una condición de carrera
```python
# carrera.py — python carrera.py
import threading, time

contador = 0
lock = threading.Lock()

def sin_lock():
    global contador
    for _ in range(1000):
        valor = contador            # 1. leer
        time.sleep(0)               # cede la CPU "en el peor momento" (amplifica la carrera)
        contador = valor + 1        # 3. escribir (con un valor viejo)

def con_lock():
    global contador
    for _ in range(1000):
        with lock:                  # sección crítica: leer-modificar-escribir ATÓMICO
            valor = contador
            time.sleep(0)
            contador = valor + 1

for f in (sin_lock, con_lock):
    contador = 0
    hilos = [threading.Thread(target=f) for _ in range(4)]
    for h in hilos: h.start()
    for h in hilos: h.join()
    print(f"{f.__name__}: {contador} de 4000")
```
Resultado típico: `sin_lock` termina con ~1 200 de 4 000; `con_lock` siempre 4 000. *(El `sleep(0)` hace visible un fallo que, en CPython, puede tardar millones de iteraciones en aparecer por azar: el fallo estaba siempre, solo estaba escondido.)*

La versión en C del mismo experimento (compílala con `gcc -O2 -pthread` y luego con `-fsanitize=thread`, que **detecta** la carrera):
```c
#include <pthread.h>
#include <stdio.h>
#define N_HILOS 4
#define ITER 1000000
static long contador = 0;
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;

static void *trabajo(void *arg) {
    (void)arg;
    for (int i = 0; i < ITER; i++) {
        pthread_mutex_lock(&m);      // comenta estas dos líneas y observa el resultado
        contador++;
        pthread_mutex_unlock(&m);
    }
    return NULL;
}

int main(void) {
    pthread_t h[N_HILOS];
    for (int i = 0; i < N_HILOS; i++) pthread_create(&h[i], NULL, trabajo, NULL);
    for (int i = 0; i < N_HILOS; i++) pthread_join(h[i], NULL);
    printf("contador = %ld (esperado %d)\n", contador, N_HILOS * ITER);
    return 0;
}
```

### 1.2 Vocabulario
| Término | Significado |
|---|---|
| **Sección crítica** | código que accede a datos compartidos y debe ejecutarse en exclusión mutua |
| **Atomicidad** | la operación parece indivisible desde fuera |
| **Invariante** | propiedad que debe cumplirse siempre que nadie tenga el lock (p. ej. `a == b`) |
| **Dato compartido mutable** | la fuente de todos los problemas: si es *inmutable* o *no compartido*, no hay carrera |
| **Thread-safe** | correcto bajo uso concurrente (documéntalo) |
| **Reentrante** | puede invocarse de nuevo antes de terminar (sin estado global) |

**Tres estrategias, en orden de preferencia:** (1) **no compartir** (cada hilo con sus datos; pasar mensajes), (2) **compartir datos inmutables**, (3) compartir mutable **con sincronización**.

## 2. Primitivas de sincronización

### 2.1 Mutex (lock)
Garantiza exclusión mutua. Reglas de oro:
- Mantén el lock **el menor tiempo posible**, pero que cubra **todo** el invariante (el test `actualizar` del Lab 4 demuestra que proteger solo la lectura y la escritura por separado **no basta**).
- Libéralo **siempre**: `with lock:` (Python), `defer mu.Unlock()` (Go), RAII (`std::lock_guard`, C++). Un `return` o una excepción a mitad de camino que se salta el `unlock` bloquea el sistema para siempre.
- No hagas E/S lenta ni llames a código desconocido con el lock tomado.
- **Granularidad:** un lock grande es simple pero serializa; muchos locks pequeños rinden más, pero aumentan el riesgo de *deadlock*.

### 2.2 Variables de condición
Permiten **esperar a que algo sea verdad** sin consumir CPU. Siempre van con un mutex y un **predicado**:
```c
pthread_mutex_lock(&m);
while (!hay_elementos)                   // ¡while, nunca if!
    pthread_cond_wait(&cv, &m);          // libera m atómicamente y duerme; al despertar re-toma m
sacar_elemento();
pthread_mutex_unlock(&m);
```
```python
with cond:                                    # cond = threading.Condition()
    cond.wait_for(lambda: len(cola) > 0)      # equivalente al while + wait
    x = cola.popleft()
```
**Por qué `while`:** (1) existen **despertares espurios**; (2) entre el `notify` y tu turno, otro hilo pudo **consumir** lo que esperabas. **`notify` vs. `notify_all`:** si distintos hilos esperan condiciones distintas en el mismo `Condition` (productores y consumidores), usa `notify_all` (o dos condiciones). Y recuerda: `notify` sin cambiar antes el estado compartido no sirve de nada.

### 2.3 Semáforos
Un contador con `acquire` (decrementa; bloquea en 0) y `release` (incrementa). Con valor inicial 1 es un mutex; con valor *k* limita a *k* usuarios concurrentes (p. ej. 10 conexiones simultáneas a una base de datos); con valor 0 sirve para **señalizar** ("avísame cuando termines"). Diferencia importante con el mutex: **cualquier** hilo puede hacer `release`.

### 2.4 Monitores
Mutex + variables de condición encapsulados en una clase: los métodos públicos toman el lock; las condiciones se esperan dentro. Es el patrón de Java (`synchronized`/`wait`/`notify`) y el que implementarás en el Lab 4 (`BufferAcotado`, `Semaforo`, `LectoresEscritores`, `PoolHilos`).

## 3. Patrones clásicos

### 3.1 Productor-consumidor (buffer acotado)
```
 productores ──► [ buffer FIFO de capacidad N ] ──► consumidores
   (esperan si está LLENO)           (esperan si está VACÍO)
```
Condiciones: *no lleno* (para poner) y *no vacío* (para sacar). Ventajas: **desacopla** velocidades y aplica ***backpressure*** (si los consumidores son lentos, los productores se frenan en vez de agotar la memoria). Es la base de las **colas de trabajo** (Fase 5: RabbitMQ, Kafka) y de los *thread pools*. Para terminar limpiamente, en lugar de una "píldora venenosa" por consumidor, el Lab 4 usa `cerrar()`: despierta a todos y los consumidores reciben `BufferCerrado` cuando ya no queda nada.

### 3.2 Lectores-escritores
Muchos lectores simultáneos **o** un escritor exclusivo. Variantes: preferencia de lectores (pueden **matar de hambre** a los escritores), preferencia de escritores (el Lab 4: un escritor en espera bloquea a los lectores nuevos) o justa. Casos reales: cachés de configuración, tablas de enrutamiento.

### 3.3 Pool de hilos y *futures*
Crear un hilo por tarea no escala (memoria de pila, coste de creación, planificación). Un **pool** mantiene *N* hilos y una cola de tareas; el `Futuro` es el **recibo** del resultado. Detalles que importan (todos probados en el Lab 4): una excepción en una tarea debe **llegar al futuro** y no matar al worker; `cerrar()` ejecuta lo pendiente y rechaza nuevo trabajo; el pool es un context manager. **Tamaño del pool:** tareas de CPU ≈ nº de núcleos; tareas de E/S ≈ mucho mayor (fórmula de Little: `concurrencia = tasa × latencia`).

### 3.4 Barreras y *latches*
Una **barrera** hace que *N* hilos esperen unos a otros en un punto antes de continuar (simulaciones por fases). Un ***latch*** (cuenta atrás) deja pasar cuando un contador llega a 0 (esperar a que arranquen *N* servicios).

## 4. Deadlock, livelock e inanición

### 4.1 Las 4 condiciones de Coffman
El *deadlock* solo es posible si se cumplen **las cuatro** a la vez:
1. **Exclusión mutua:** el recurso no se comparte.
2. **Retener y esperar:** se tiene un recurso y se pide otro.
3. **No apropiación:** nadie puede quitarle el recurso a su dueño.
4. **Espera circular:** A espera a B, B espera a ... y alguien espera a A.

```python
# Deadlock clásico: dos hilos toman los mismos locks en orden OPUESTO
import threading, time
a, b = threading.Lock(), threading.Lock()

def hilo1():
    with a:
        time.sleep(0.1)
        if not b.acquire(timeout=1):         # con timeout para que el ejemplo no se cuelgue
            print("hilo1: posible deadlock")
        else:
            b.release()

def hilo2():
    with b:
        time.sleep(0.1)
        if not a.acquire(timeout=1):
            print("hilo2: posible deadlock")
        else:
            a.release()

t1, t2 = threading.Thread(target=hilo1), threading.Thread(target=hilo2)
t1.start(); t2.start(); t1.join(); t2.join()
```

### 4.2 Estrategias
| Enfoque | Cómo | Ejemplo |
|---|---|---|
| **Prevención** | romper una condición de Coffman | **orden global de adquisición** de locks (rompe la espera circular): los filósofos del Lab 4 |
| **Evitación** | conceder solo si el estado sigue siendo *seguro* | **algoritmo del banquero** (`secuencia_segura` en el Lab 4) |
| **Detección y recuperación** | buscar ciclos en el **grafo de espera**; matar o revertir a una víctima | bases de datos: detectan el ciclo y abortan una transacción (`detectar_deadlock`) |
| **Timeouts** | `acquire(timeout=...)` y reintento con *backoff* aleatorio | cuidado: pueden causar *livelock* |
| **Ignorar** (*avestruz*) | asumir que ocurre muy rara vez | muchos SO de propósito general lo hacen |

- **Livelock:** todos *se mueven* pero nadie avanza (dos personas que se esquivan en un pasillo). Remedio: aleatoriedad.
- **Inanición:** un hilo nunca obtiene el recurso (lectores que bloquean a los escritores). Remedio: *aging*, colas justas.
- **Inversión de prioridades:** un hilo de baja prioridad con un lock bloquea a uno de alta (fallo famoso del *Mars Pathfinder*, 1997; se corrige con *priority inheritance*).

### 4.3 Reglas prácticas
1. Define un **orden total** de los locks y documéntalo; toma siempre en ese orden.
2. No llames a código externo (callbacks) con un lock tomado.
3. Prefiere **un lock por estructura** a "locks entrelazados" por operación.
4. Si necesitas varios locks de golpe, usa utilidades que los tomen ordenados (`std::scoped_lock`, `with a, b` en orden fijo).

## 5. Modelos de concurrencia
| Modelo | Idea | Ejemplos |
|---|---|---|
| **Hilos + memoria compartida** | locks y variables de condición | C/C++/Java, `threading` |
| **Pasaje de mensajes / CSP** | "no comuniques compartiendo memoria; comparte memoria comunicando" | canales y *goroutines* de **Go** |
| **Actores** | cada actor tiene su estado y un buzón | Erlang/Elixir, Akka |
| **Bucle de eventos (E/S multiplexada)** | un hilo atiende miles de conexiones con `epoll`/`kqueue`; nada bloquea | Node.js, `asyncio`, nginx |
| **Paralelismo de datos** | dividir datos entre núcleos | `multiprocessing`, OpenMP, GPU |
| **Memoria transaccional / inmutabilidad** | reducir el estado mutable | Clojure, Rust (*ownership*) |

- **GIL de Python:** impide ejecutar bytecode en paralelo con hilos; para CPU usa procesos. Los hilos de Python **sí** ayudan con E/S bloqueante.
- **Rust** previene en tiempo de compilación las carreras de datos (`Send`/`Sync`, préstamos).
- **Modelo de memoria:** sin sincronización, el compilador y la CPU pueden **reordenar** lecturas/escrituras; una escritura de un hilo puede no ser visible para otro. Los locks y las operaciones **atómicas** (`std::atomic`, `sync/atomic`) incluyen las *barreras de memoria* necesarias.
- **Falso compartir (*false sharing*):** dos hilos escriben variables **distintas** que caen en la **misma línea de caché** (64 B); el protocolo de coherencia hace "rebotar" la línea entre núcleos y el rendimiento se desploma. Solución: *padding* o alinear a 64 B (`alignas(64)`).
- **Atomics y *lock-free*:** `compare-and-swap` permite contadores y colas sin locks, pero son extremadamente difíciles de hacer bien (problema ABA). Empieza con locks; mide; optimiza solo si hay evidencia.

## 6. Diagnóstico de sistemas: observar en vez de adivinar
> Regla de oro: **un síntoma → una hipótesis → una medición**. Nunca cambies código "por si acaso".

### 6.1 Herramientas esenciales
| Pregunta | Linux / WSL2 | Windows nativo |
|---|---|---|
| ¿Qué procesos hay y cuánto consumen? | `ps aux`, `top`/`htop`, `ps --forest` | Administrador de tareas, `Get-Process`, **Process Explorer** (Sysinternals) |
| ¿Qué archivos y sockets tiene abiertos un proceso? | `lsof -p PID`, `ls -l /proc/PID/fd` | Process Explorer, `handle.exe` |
| ¿Quién escucha en qué puerto? | `ss -tlnp` (o `netstat -tlnp`) | `netstat -ano`, `Get-NetTCPConnection` |
| ¿Qué syscalls hace? | `strace -f -tt -T cmd`, `strace -p PID` | **Process Monitor** (Sysinternals) |
| ¿Qué bibliotecas llama? | `ltrace`, `ldd binario` | Dependencies, `dumpbin /dependents` |
| ¿Por qué se cuelga? | `gdb -p PID` → `thread apply all bt` | WinDbg, Visual Studio |
| ¿Fuga o corrupción de memoria? | `valgrind --leak-check=full`, ASan (`-fsanitize=address`) | AddressSanitizer en MSVC/clang, Dr. Memory |
| ¿Carreras de datos? | **ThreadSanitizer** (`-fsanitize=thread`), `valgrind --tool=helgrind` | ThreadSanitizer (clang) |
| ¿Dónde se gasta la CPU? | `perf top`, `perf record`/`report`, *flame graphs*; en Python `cProfile` | WPA/ETW, `py-spy` |
| ¿Qué pasa en la red? | `tcpdump -i any port 8080`, `ss -ti`, `curl -v` | **Wireshark**, `curl.exe -v`, `Test-NetConnection` |
| ¿Cómo resuelve DNS? | `dig +trace ejemplo.com`, `nslookup` | `Resolve-DnsName`, `nslookup` |

### 6.2 `strace` en 5 minutos
```bash
strace -f -e trace=file,network -o salida.txt python3 mi_script.py
strace -c ls /usr                     # resumen: nº de llamadas y tiempo por syscall
strace -p $(pidof mi_servidor) -e trace=accept,read,write   # observar un proceso vivo
```
Fragmento ilustrativo (los números varían):
```
openat(AT_FDCWD, "/etc/ld.so.cache", O_RDONLY|O_CLOEXEC) = 3
openat(AT_FDCWD, "config.json", O_RDONLY)                 = -1 ENOENT (No existe el fichero o el directorio)
socket(AF_INET, SOCK_STREAM, IPPROTO_TCP)                 = 4
connect(4, {sa_family=AF_INET, sin_port=htons(443), sin_addr=inet_addr("93.184.216.34")}, 16) = 0
```
**Lectura:** `ENOENT` en `config.json` explica por qué "no encuentra la configuración" (¿directorio de trabajo equivocado?). `strace` resuelve "¿qué *realmente* está haciendo?" sin código fuente. El análogo para el kernel de una **espera infinita** es ver el proceso bloqueado en `futex(...)` (lock/condición) o `read(...)` (E/S).

### 6.3 `gdb` mínimo (C)
```bash
gcc -g -O0 -o prog prog.c           # -g = símbolos de depuración
gdb ./prog
(gdb) break main                    # punto de interrupción
(gdb) run arg1 arg2
(gdb) next / step / finish          # sobre, dentro, hasta salir
(gdb) print variable                # inspeccionar
(gdb) bt                            # backtrace (pila de llamadas)
(gdb) info threads / thread apply all bt     # depurar un deadlock: ¿dónde está cada hilo?
(gdb) watch contador                # parar cuando cambie
```
Para un programa **colgado**: `gdb -p PID` y `thread apply all bt`: verás cada hilo esperando en `pthread_mutex_lock` y qué lock espera; el ciclo de espera aparece a simple vista.

### 6.4 `valgrind` y *sanitizers*
```bash
valgrind --leak-check=full --show-leak-kinds=all ./prog
gcc -g -fsanitize=address,undefined -o prog prog.c && ./prog      # más rápido que valgrind
gcc -g -fsanitize=thread -o prog prog.c && ./prog                 # detecta carreras de datos
```
Un informe típico de fuga indica el tamaño, el número de bloques y la **pila de la asignación**: ve directo a esa línea. Una ejecución "limpia" con `valgrind` y los sanitizers es un **criterio de aceptación** del Proyecto 1.

### 6.5 Método de diagnóstico (el que usan los equipos de SRE)
1. **Define el síntoma** con una métrica (latencia p99 sube de 40 ms a 2 s).
2. **Mira primero lo barato:** `top`, `df -h`, `free -m`, `dmesg | tail`, `ss -s`, logs.
3. **Método USE** (Brendan Gregg): para cada recurso revisa **U**tilización, **S**aturación y **E**rrores (CPU, memoria, disco, red).
4. **Formula una hipótesis falsable** y haz **una** medición que la confirme o descarte.
5. **Cambia una cosa a la vez** y mide de nuevo.
6. **Documenta** (plantilla *postmortem*): línea de tiempo, causa raíz, qué lo detectó, acciones.

### 6.6 SSH y WSL2 (acceso remoto)
```bash
ssh-keygen -t ed25519 -C "mi-maquina"        # genera el par de claves (acepta una passphrase)
ssh-copy-id usuario@servidor                 # instala la clave pública en el servidor
ssh usuario@servidor                          # sesión remota
ssh -L 8080:localhost:80 usuario@servidor     # túnel: tu puerto 8080 → puerto 80 del servidor
scp archivo usuario@servidor:/tmp/            # copiar
```
Configura `~/.ssh/config` con `Host`, `HostName`, `User`, `IdentityFile` para abreviar. **Nunca** compartas la clave **privada** (`id_ed25519`); solo la `.pub`. En WSL2, `wsl --list -v` muestra distribuciones; `wsl --shutdown` reinicia la máquina virtual; el sistema de archivos de Windows está en `/mnt/c` (más lento que el de Linux: trabaja en `~/proyectos` para compilar).

## 7. Laboratorio de este módulo — Lab 4 (`ejercicios/fase_03/lab04_concurrencia.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| 1 | `ContadorSeguro` (`incrementar`, `actualizar`, `valor`) | exclusión mutua y atomicidad del *leer-modificar-escribir* |
| 2 | `BufferAcotado` (`poner`, `sacar`, `cerrar`, timeouts) | productor-consumidor con `Condition`; cierre limpio |
| 3 | `Semaforo` (con `timeout` y *context manager*) | semáforo contador desde cero |
| 4 | `LectoresEscritores` (preferencia de escritores) | inanición y justicia |
| 5 | `Futuro` + `PoolHilos` | pool, resultados diferidos y propagación de excepciones |
| 6 | `detectar_deadlock`, `secuencia_segura`, `filosofos` | grafo de espera, banquero, orden global de locks |

**Notas para resolverlo:**
- Los tests **fuerzan cambios de hilo** (`sys.setswitchinterval(1e-6)`) y usan *timeouts* de seguridad: un deadlock hará fallar el test en lugar de colgar la terminal.
- Solo se permiten `Lock`, `RLock`, `Condition`, `Event` y `Thread` de `threading`. Los tests usan `threading.Barrier` **solo en el lado de prueba**.
- Si un test falla **a veces**, es un bug real de sincronización, no del test: vuelve al invariante y pregúntate "¿qué intercalado rompe esto?". Ejecútalo 20 veces: `for ($i=0; $i -lt 20; $i++) { python -m unittest test_lab04_concurrencia }` (PowerShell).
- En `detectar_deadlock`, cada proceso espera como máximo un recurso: el grafo tiene **grado de salida ≤ 1**, y basta seguir cadenas marcando lo visitado (O(n)). Una versión que reinicia la búsqueda desde cada nodo falla el test de 20 000 procesos.

**Proyecto 1 — MVP (semana 10):** tu shell debe soportar pipelines de N comandos, redirecciones, `&` y builtins. Verifícalo con `valgrind` y con `lsof -p` (sin descriptores colgados) y compáralo contra la salida del `Shell` del Lab 6.

## 8. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `if` antes de `wait` | `while`/`wait_for` con predicado |
| Proteger lectura y escritura por separado | El lock cubre **toda** la operación que mantiene el invariante |
| Olvidar `unlock` en las rutas de error | RAII / `with` / `defer` |
| Tomar locks en distinto orden | Orden global documentado |
| `notify` en vez de `notify_all` con condiciones distintas | `notify_all` o condiciones separadas |
| Llamar callbacks con el lock tomado | Copia lo necesario, suelta el lock y luego llama |
| Un hilo por petición, sin límite | Pool acotado + cola con *backpressure* |
| "Arreglar" una carrera añadiendo `sleep` | Eso solo cambia la probabilidad; arregla el invariante |
| No probar bajo estrés | Muchos hilos, intervalos de cambio mínimos, ThreadSanitizer, repetir 100 veces |
| Depurar con `print` en código concurrente | Logs con marca de tiempo y ID de hilo, `strace`, `gdb`, TSan |
| Cambiar cosas "a ver si funciona" | Hipótesis → medición → un cambio |

## 9. Ejercicios guiados
1. Ejecuta `carrera.py` y mide cuántas actualizaciones se pierden al subir hilos (2, 4, 8) y al quitar el `sleep(0)`. Explica los resultados.
2. Compila el contador en C con y sin mutex; añade `-fsanitize=thread` y lee el informe de TSan.
3. Implementa en C un productor-consumidor con `pthread_mutex_t` y dos `pthread_cond_t` (*no lleno* y *no vacío*); pruébalo con 3 productores y 2 consumidores.
4. Reproduce el deadlock de dos locks, captúralo con `gdb -p` (o `py-spy dump`) y arréglalo con orden global.
5. Con el Lab 4, calcula con `secuencia_segura` si un estado concreto del banquero es seguro y encuentra una petición que lo vuelva **inseguro**.
6. Escribe un *stress test* para tu `BufferAcotado`: 8 productores, 8 consumidores, 10⁵ elementos cada uno; verifica que no se pierde ni duplica nada.
7. Ejecuta `strace -c` sobre `python3 -c "print('hola')"` y sobre `ls`; compara el nº de syscalls y explica las diferencias.
8. Usa `strace -e trace=file` para descubrir de dónde carga un programa su configuración. Provoca un `ENOENT` y encuéntralo.
9. Ejecuta `valgrind` sobre un programa con una fuga a propósito (`malloc` sin `free`) y relaciona el informe con la línea.
10. (Reto) Implementa un **lock con *ticket*** (justo, FIFO) con `Condition` y compara su justicia con `Lock` bajo contención.

## 10. Preguntas de entrevista técnica
1. ¿Qué es una condición de carrera? Da un ejemplo y cómo se arregla.
2. Diferencia entre mutex y semáforo. ¿Cuándo usarías cada uno?
3. ¿Por qué se espera una variable de condición en un `while` y no en un `if`?
4. Explica las cuatro condiciones de Coffman y cómo romperías cada una.
5. Diseña un productor-consumidor con buffer acotado. ¿Cómo lo cierras limpiamente?
6. ¿Qué es *thread-safe*? ¿Es `x += 1` seguro en Python con hilos?
7. ¿Qué es el *false sharing* y cómo se detecta?
8. ¿Cuándo prefieres procesos, hilos o `asyncio`? ¿Qué limita al GIL?
9. Tu servicio está al 5 % de CPU pero las peticiones tardan 3 s: ¿cómo lo investigas?
10. Un proceso está colgado en producción: ¿qué herramientas usas y en qué orden?
11. ¿Cómo evitarías el deadlock en la transferencia de dinero entre dos cuentas (`transferir(a, b, monto)`)?

## 11. Cierre del módulo
Con el Lab 4 en verde sabes construir y razonar sobre las piezas de las que dependen colas, *pools* y servidores. Con las herramientas de §6 ya no depuras a ciegas. En el módulo final aplicarás todo a la **red**: protocolos, sockets y un servidor real concurrente.

**Anterior:** [modulo_02.md](modulo_02.md) · **Siguiente:** [modulo_04.md](modulo_04.md)
