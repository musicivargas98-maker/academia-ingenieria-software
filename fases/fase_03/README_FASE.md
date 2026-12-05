# Fase 3 — Arquitectura de Computadores, Sistemas Operativos y Redes

| | |
|---|---|
| **Duración** | 3–4 meses (≈ 14 semanas a 15–20 h/semana) |
| **Referentes** | Nand2Tetris · CMU 15-213 (*CS:APP*) · MIT 6.1810 (xv6) · Stanford CS144 · *OSTEP* · Kurose & Ross |
| **Lenguajes** | Python 3 (laboratorios verificables en cualquier máquina) + **C** (obligatorio para leer/escribir código de sistemas) + **Go** o **Rust** (uno de los dos, para el proyecto) |
| **Herramientas** | WSL2 (Ubuntu) o Linux, `gcc`/`clang`, `gdb`, `strace`, `valgrind`, `curl`, `tcpdump`/**Wireshark**, `htop`, `ss`, `dig`, `ssh` |
| **Proyectos** | (1) Shell con pipes, redirecciones y procesos en segundo plano · (2) Servidor HTTP multihilo desde cero sobre sockets TCP |
| **Laboratorios** | `ejercicios/fase_03/` (6 retos, 318 tests: lógica digital, CPU, SO, concurrencia, redes, shell y servidor) |
| **Prerrequisito** | Fase 1 y Fase 2: recursión, estructuras de datos, Big O, tests, Git, terminal |

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. Explicar **cómo una compuerta se convierte en un computador**: ALU, registros, memoria, ciclo fetch-decode-execute y por qué un programa "es solo datos".
2. Razonar sobre el **rendimiento real**: jerarquía de memoria, localidad, cachés, pipeline; predecir por qué un recorrido de matriz por columnas es 10× más lento.
3. Leer **ensamblador x86-64** básico, entender la pila, la convención de llamadas y por qué ocurre un *buffer overflow* y cómo se mitiga.
4. Describir y simular lo que hace un **sistema operativo**: procesos, hilos, planificación, memoria virtual, TLB, *page faults*, asignación dinámica y sistemas de archivos con inodos.
5. Escribir **código concurrente correcto**: mutex, variables de condición, semáforos, productor-consumidor, lectores-escritores; diagnosticar condiciones de carrera y *deadlocks*.
6. Entender **redes de extremo a extremo**: IP/CIDR, TCP (handshake, control de flujo y congestión), DNS, HTTP/1.1–3, TLS y la API de **sockets**.
7. Usar **herramientas de diagnóstico** (`strace`, `lsof`, `ss`, `tcpdump`, Wireshark, `valgrind`, `gdb`) para observar un sistema real en lugar de adivinar.
8. Construir dos sistemas reales de bajo nivel: un **shell** y un **servidor HTTP concurrente**.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo | Laboratorios |
|---|---|---|---|---|
| 1 | Lógica digital, CPU, jerarquía de memoria y ensamblador | 1–4 | [modulo_01.md](modulo_01.md) | Labs 1 y 2 |
| 2 | Sistemas operativos: procesos, planificación, memoria virtual y archivos | 5–8 | [modulo_02.md](modulo_02.md) | Lab 3 |
| 3 | Concurrencia y diagnóstico de sistemas | 9–10 | [modulo_03.md](modulo_03.md) | Lab 4 |
| 4 | Redes (TCP/IP, DNS, HTTP, TLS, sockets) y proyectos de la fase | 11–14 | [modulo_04.md](modulo_04.md) | Labs 5 y 6 + proyectos |

> **Correspondencia con `index.html`:** los 8 módulos del campus se agrupan así: *Lógica digital y CPU* + *Jerarquía de memoria y ensamblador* → módulo 1; *Procesos, hilos y planificación* + *Memoria virtual y sistemas de archivos* → módulo 2; *Concurrencia* + *Diagnóstico de sistemas* → módulo 3; *Redes* + *Proyectos de Fase 3* → módulo 4. Marca cada casilla del campus cuando completes su tema.

## 3. Temas obligatorios
- **Arquitectura:** compuertas y NAND universal, circuitos combinacionales y secuenciales, ALU, complemento a dos, registros y RAM, arquitectura de Von Neumann, ISA, ciclo de instrucción, *pipelining* y riesgos (*hazards*), predicción de saltos, ley de Amdahl.
- **Memoria:** localidad espacial/temporal, cachés (directa, asociativa por conjuntos, LRU, escritura *write-back*), AMAT, paginación, TLB, memoria virtual.
- **Ensamblador y C:** registros x86-64, convención System V AMD64, *stack frames*, punteros, `malloc`/`free`, desbordamientos, canarios, NX, ASLR.
- **Sistemas operativos:** modo usuario/kernel, *system calls*, interrupciones, procesos (`fork`/`exec`/`wait`/`pipe`/`dup2`), señales, hilos, planificación (FCFS, SJF, SRTF, RR, MLFQ, CFS), memoria virtual (paginación, *demand paging*, copy-on-write, reemplazo de páginas, *thrashing*), asignadores, sistemas de archivos (inodos, bloques, *journaling*), E/S.
- **Concurrencia:** condiciones de carrera, secciones críticas, mutex, variables de condición, semáforos, monitores, lectores-escritores, productor-consumidor, *deadlock* (condiciones de Coffman), inanición, *livelock*, modelo de memoria (nociones), *thread pools*, E/S multiplexada (`select`/`epoll`), `async`.
- **Redes:** modelo de capas, Ethernet/ARP, IPv4/IPv6, CIDR y enrutamiento, NAT, TCP, UDP, QUIC, DNS, HTTP/1.1/2/3, WebSockets, TLS 1.3 y certificados, sockets BSD.
- **Observabilidad:** `ps`, `top`/`htop`, `lsof`, `ss`/`netstat`, `strace`, `ltrace`, `perf` (nociones), `valgrind`, `gdb`, `tcpdump`, Wireshark, `curl -v`, `dig`, SSH.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Construir una ALU de 16 bits solo con NAND (Lab 1) y explicar cada señal de control.
- [ ] Escribir y ejecutar a mano un programa en ensamblador sencillo (bucle, llamada recursiva) y predecir el estado de pila y registros.
- [ ] Dibujar de memoria el *stack frame* de una función C y explicar cómo un `strcpy` sin límites puede secuestrar el flujo de control.
- [ ] Calcular la tasa de aciertos de una caché para un patrón de accesos y justificar por qué cambia al reordenar bucles.
- [ ] Hacer a mano un diagrama de Gantt con FCFS, SJF, SRTF y RR, y calcular espera/retorno/respuesta.
- [ ] Traducir una dirección virtual con una tabla de dos niveles y simular reemplazo FIFO/LRU/óptimo (incluida la anomalía de Belady).
- [ ] Implementar de memoria un productor-consumidor con variables de condición y explicar por qué se espera con `while`/`wait_for` y no con `if`.
- [ ] Reproducir un *deadlock*, detectarlo con el grafo de espera y arreglarlo con orden global de locks.
- [ ] Capturar con Wireshark/tcpdump un handshake TCP y una petición HTTP y señalar cada campo.
- [ ] Explicar "¿qué ocurre cuando escribes una URL y pulsas Enter?" con profundidad de entrevista (DNS → TCP → TLS → HTTP → render).
- [ ] Usar `strace` para averiguar qué archivos abre un programa y por qué falla.
- [ ] Laboratorios `ejercicios/fase_03/` en verde (6/6).

## 5. Recursos de la fase
- 🎓 **Nand2Tetris** (parte I: del NAND a una computadora; gratis, la base del Lab 1), **CMU 15-213** (*Introduction to Computer Systems*) con el libro **CS:APP** de Bryant y O'Hallaron, **MIT 6.1810** (*Operating System Engineering*, el kernel educativo **xv6**), **Stanford CS144** (implementar TCP desde cero) y *Computer Networking: A Top-Down Approach* (Kurose & Ross).
- 📖 **OSTEP** (*Operating Systems: Three Easy Pieces*, gratuito online; estructura de los módulos 2 y 3), *The Linux Programming Interface* (referencia), *TCP/IP Illustrated* (referencia), **TeachYourselfCS**.
- 🧩 **CodeCrafters** ("Build your own Shell/HTTP server/Redis"), el desafío de *Beej's Guide to Network Programming*, **Julia Evans** (zines sobre `strace`, DNS, redes), **Wireshark** (sample captures).
- Material de la Academia: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md).

## 6. Preparar el entorno (hacer en la semana 1)
Los laboratorios corren en cualquier sistema con **Python 3.10+** (Windows incluido): no necesitas nada más para ponerlos en verde. Para C, Go y las herramientas de diagnóstico usa Linux:

```powershell
# Windows 10/11: instala WSL2 con Ubuntu (requiere reiniciar)
wsl --install -d Ubuntu
```
```bash
# Dentro de Ubuntu (WSL2):
sudo apt update && sudo apt install -y build-essential gdb valgrind strace ltrace \
    lsof net-tools iproute2 dnsutils tcpdump curl netcat-openbsd apache2-utils
gcc --version && gdb --version
```
- En VS Code instala la extensión **WSL** y abre tu carpeta con `code .` desde Ubuntu.
- Wireshark se instala en **Windows** (captura en tus interfaces reales); `tcpdump` dentro de WSL2 solo ve el tráfico de WSL.
- Verifica que ejecutas los tests de Python igual que en las fases anteriores: `python -m unittest discover -s ejercicios/fase_03`.

## 7. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Entorno WSL2, compuertas, NAND, circuitos combinacionales | Lab 1 (compuertas y buses) |
| 2 | Sumador, complemento a dos, ALU, lógica secuencial | Lab 1 completo en verde |
| 3 | Von Neumann, ciclo de instrucción, ensamblador, pila | Lab 2 (CPU y ensamblador) |
| 4 | Jerarquía de memoria, cachés, localidad, buffer overflow | Lab 2 completo + experimento de matrices en C |
| 5 | Procesos, `fork`/`exec`/`wait`, señales, hilos | Mini-programa en C que lance un pipeline a mano |
| 6 | Planificación de CPU (FCFS…MLFQ/CFS) | Lab 3 (planificadores y métricas) |
| 7 | Memoria virtual, TLB, reemplazo de páginas, asignadores | Lab 3 (MMU, páginas, asignador) |
| 8 | Sistemas de archivos, inodos, *journaling*, E/S | Lab 3 completo + **inicio Proyecto 1 (shell)** |
| 9 | Races, mutex, condiciones, semáforos, productor-consumidor | Lab 4 (primera mitad) |
| 10 | Deadlock, lectores-escritores, pool de hilos, `strace`/`gdb`/`valgrind` | Lab 4 completo + Proyecto 1 MVP |
| 11 | Capas, IP/CIDR, checksum, TCP, congestión | Lab 5 (primera mitad) |
| 12 | DNS, HTTP, TLS, captura con Wireshark | Lab 5 completo |
| 13 | Sockets, modelos de servidor, shell en Python (prototipo) | Lab 6 + **inicio Proyecto 2 (servidor)** |
| 14 | Pruebas de carga, endurecimiento, repaso, quiz ≥ 80 % | Proyectos publicados y cierre de fase |

**Ritmo de práctica:** 1 sesión semanal de "lectura de código de sistemas" (xv6, un shell pequeño, el servidor `http.server` de Python) y 1 de depuración con `gdb`/`strace` sobre un programa que falle a propósito.

## 8. Proyectos reales de portafolio

### Proyecto 1 — Shell con pipes, redirecciones y procesos en segundo plano
**Problema:** construir un intérprete de comandos interactivo como bash, usando procesos reales del sistema operativo.

**MVP (obligatorio)**
- Bucle REPL con *prompt*, lectura de línea y salida limpia con `exit` y `Ctrl+D`.
- Parser de la gramática del Lab 6: palabras, comillas simples/dobles, `|`, `<`, `>`, `>>`, `&`.
- Ejecutar programas con `fork` + `execvp` + `waitpid` (C) o `os/exec` (Go) / `std::process` (Rust).
- **Pipes** entre N comandos con `pipe()` y `dup2()`, cerrando correctamente los extremos sobrantes.
- Redirecciones de entrada/salida (`open` + `dup2`).
- Builtins `cd`, `pwd`, `exit`, `export`.
- Procesos en segundo plano con `&` y recolección de zombis (`waitpid(-1, WNOHANG)`).
- Códigos de salida (`$?`) y mensajes de error con `perror`/`strerror`.
- Pruebas: un *script* de integración (Python o Bash) que ejecute casos y compare salidas; `valgrind --leak-check=full` sin fugas.

**Nivel avanzado**
- Control de trabajos (`jobs`, `fg`, `bg`, `Ctrl+Z`) con grupos de procesos y `tcgetpgrp`/`tcsetpgrp`.
- Señales: `Ctrl+C` interrumpe el hijo en primer plano, no el shell.
- Historial, edición de línea (`readline`) y autocompletado con la **Tab**.
- Expansión de variables, `~`, comodines (`glob`), sustitución de comandos `$(...)`.
- Scripts (`./mi_shell script.sh`), `&&`, `||`, `;` y `if`/`while` simples.

**Estructura sugerida**
```
mishell/
├── src/{main.c,lexer.c,parser.c,exec.c,builtins.c,jobs.c}
├── include/*.h
├── tests/{run_tests.py,casos/*.txt}
├── Makefile
└── README.md   (gramática, diagrama de procesos y descriptores, decisiones de diseño, limitaciones)
```
**Criterios de aceptación:** `ls | grep c | wc -l`, `sort < in > out`, `sleep 1 &` y `cd` funcionan; sin zombis (`ps` limpio); sin fugas ni descriptores abiertos de más (`lsof -p`); README con el diagrama de tuberías.

> **Atajo pedagógico:** el Lab 6 ya implementa el *parser* y un ejecutor con `subprocess` en Python. Úsalo para validar tu diseño y como **oráculo de pruebas**: la misma línea debe producir la misma salida en tu shell en C/Go/Rust.

### Proyecto 2 — Servidor HTTP multihilo desde cero
**Problema:** servir archivos estáticos con HTTP/1.1 sobre sockets TCP, con varios clientes a la vez.

**MVP (obligatorio)**
- `socket` → `bind` → `listen` → `accept`, con `SO_REUSEADDR` (en Windows no uses este flag para escuchar).
- Parser de peticiones HTTP/1.1 (línea, cabeceras, `Content-Length`) con errores `400`/`405`/`505`.
- Respuestas `200`, `404`, `403`, `500` con `Content-Type` por extensión y `Content-Length` exacto; soporte de `HEAD`.
- **Pool de hilos** de tamaño fijo (no un hilo por conexión sin límite).
- **Timeouts** de lectura para sobrevivir a clientes lentos o muertos.
- **Protección contra *path traversal*** (la función `ruta_segura` del Lab 6, reescrita en tu lenguaje) con pruebas explícitas.
- Registro de accesos (`log` con IP, método, ruta, estado, bytes, tiempo).
- Pruebas con `curl -v`, con un script concurrente y con `ab -n 5000 -c 100`/`wrk`; reporte de latencia y *throughput*.

**Nivel avanzado**
- *Keep-alive* (`Connection: keep-alive`) y peticiones en la misma conexión.
- Rangos (`Range`/`206`), `If-Modified-Since`/`304` y `Cache-Control`.
- **TLS** con certificado autofirmado para pruebas (`openssl` + biblioteca TLS del lenguaje).
- Comparar tres arquitecturas con el mismo benchmark: hilo por conexión, pool y **E/S multiplexada** (`epoll`/`selectors`/`asyncio`); publicar gráficos.
- Limitación de tasa (*rate limiting*) por IP y defensa contra *slowloris*.
- Despliegue con `systemd` o contenedor mínimo.

**Estructura sugerida**
```
servidor-http/
├── src/{main,socket_server,http_parser,router,static_files,pool}.*
├── tests/{test_parser.py,test_traversal.py,test_concurrencia.py}
├── bench/{ab_resultados.md,graficos/}
├── www/ (sitio de prueba)
└── README.md   (arquitectura, diagrama de peticiones, resultados de carga, modelo de amenazas)
```
**Criterios de aceptación:** soporta ≥ 100 conexiones concurrentes sin perder peticiones; ningún cliente lento bloquea a los demás más que el *timeout*; `curl --path-as-is http://localhost:8080/../secreto` responde 403/404; README con tabla de resultados de carga y análisis honesto de cuellos de botella.

## 9. Evaluación de cierre de fase
1. 8 módulos marcados en `index.html`.
2. `python ejercicios/fase_03/verificar_fase_03.py` → **6/6 labs**.
3. Quiz Fase 3 con ≥ 80 %.
4. Ambos proyectos en GitHub con README, pruebas y resultados medidos.
5. Un **postmortem personal** de un fallo de concurrencia o de red que provocaste (plantilla `BLAMELESS_POSTMORTEM.md`), con la evidencia obtenida de `strace`, `gdb` o Wireshark.
6. Una **explicación oral grabada** (5–8 min) de "qué ocurre al escribir una URL en el navegador", sin apuntes.

## 10. Errores típicos de la fase
- **Tratar el SO como una caja negra:** si nunca has visto un `strace`, no sabes qué hace tu programa.
- **Esperar con `if` en lugar de `while`** en variables de condición (despertares espurios) y olvidar liberar el mutex en las rutas de error.
- **Cerrar mal los extremos de un `pipe`:** el lector nunca recibe EOF y el shell se cuelga. Regla: cada proceso cierra los descriptores que no usa.
- **Zombis y fugas de descriptores:** todo `fork` necesita su `wait`; todo `open` su `close`.
- **Asumir que `recv` devuelve un mensaje completo:** TCP es un *flujo de bytes*; el delimitado es tu responsabilidad (por eso existen `Content-Length` y `\r\n\r\n`).
- **Servidores sin timeouts ni límites:** un solo cliente malicioso puede agotar hilos, memoria o descriptores.
- **Concatenar rutas del cliente** sin normalizar (*path traversal*) o confiar en `startswith` sin separador.
- **Medir rendimiento con una sola ejecución** o sin descartar el calentamiento: usa percentiles (p50/p95/p99), no promedios.
- **Optimizar sin entender la jerarquía de memoria:** la complejidad asintótica no te avisa de los fallos de caché.
