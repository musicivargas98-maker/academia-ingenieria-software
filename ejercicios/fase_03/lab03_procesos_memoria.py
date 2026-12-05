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

def _fusionar(gantt):
    raise NotImplementedError('Completa _fusionar')

def fcfs(procesos):
    """First-Come First-Served (no apropiativo). Desempate: orden de la lista."""
    raise NotImplementedError('Completa fcfs')

def sjf(procesos):
    """Shortest Job First NO apropiativo.

    Cuando la CPU queda libre se elige, entre los ya llegados, el de menor
    duración; empate → menor llegada → menor posición en la lista.
    """
    raise NotImplementedError('Completa sjf')

def srtf(procesos):
    """Shortest Remaining Time First (SJF apropiativo), decidiendo en cada unidad de tiempo.

    En cada instante corre el proceso llegado con menor tiempo restante;
    empate → menor llegada → menor posición en la lista (así no hay
    apropiación innecesaria entre iguales).
    """
    raise NotImplementedError('Completa srtf')

def round_robin(procesos, quantum):
    """Round Robin con `quantum` > 0 (ValueError si no).

    Regla de desempate: los procesos que llegan en el instante en que termina
    un quantum entran a la cola ANTES que el proceso que acaba de ser expulsado.
    """
    raise NotImplementedError('Completa round_robin')

def metricas(procesos, gantt):
    """Devuelve `{nombre: {"retorno", "espera", "respuesta"}}`.

    retorno   = fin - llegada          (turnaround)
    espera    = retorno - duración     (tiempo en cola de listos)
    respuesta = primer inicio - llegada
    """
    raise NotImplementedError('Completa metricas')

def promedios(m):
    """Promedia cada métrica de la salida de `metricas`. Devuelve dict con las mismas claves."""
    raise NotImplementedError('Completa promedios')

def _validar_marcos(marcos):
    raise NotImplementedError('Completa _validar_marcos')

def fallos_fifo(referencias, marcos):
    """Número de fallos de página con reemplazo FIFO."""
    raise NotImplementedError('Completa fallos_fifo')

def fallos_lru(referencias, marcos):
    """Número de fallos de página con reemplazo LRU (menos recientemente usada)."""
    raise NotImplementedError('Completa fallos_lru')

def fallos_optimo(referencias, marcos):
    """Número de fallos con el algoritmo ÓPTIMO de Belady (expulsa la página cuyo
    próximo uso está más lejos; si nunca se vuelve a usar, esa se expulsa primero)."""
    raise NotImplementedError('Completa fallos_optimo')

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
        raise NotImplementedError('Completa MMU.__init__')

    def traducir(self, dv):
        raise NotImplementedError('Completa MMU.traducir')

    def mapear(self, pagina, marco):
        raise NotImplementedError('Completa MMU.mapear')

    def desmapear(self, pagina):
        raise NotImplementedError('Completa MMU.desmapear')

    def vaciar_tlb(self):
        raise NotImplementedError('Completa MMU.vaciar_tlb')

def traducir_dos_niveles(dv, directorio, bits_l1, bits_l2, bits_offset):
    """Traducción con tabla de páginas de DOS niveles.

    `dv` se divide, de izquierda a derecha, en `bits_l1` bits (índice en el
    directorio), `bits_l2` bits (índice en la tabla de segundo nivel) y
    `bits_offset` bits.  `directorio` es `{i1: {i2: marco}}`.
    Devuelve la dirección física.  Si falta cualquier nivel lanza
    `FalloDePagina((i1, i2))`.  Si `dv` no cabe en los bits indicados o es
    negativo lanza ValueError.
    """
    raise NotImplementedError('Completa traducir_dos_niveles')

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
        raise NotImplementedError('Completa Asignador.__init__')

    def malloc(self, n, estrategia='first'):
        raise NotImplementedError('Completa Asignador.malloc')

    def free(self, direccion):
        raise NotImplementedError('Completa Asignador.free')

    def libres(self):
        raise NotImplementedError('Completa Asignador.libres')

    def usados(self):
        raise NotImplementedError('Completa Asignador.usados')

    def fragmentacion_externa(self):
        raise NotImplementedError('Completa Asignador.fragmentacion_externa')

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
        raise NotImplementedError('Completa MiniFS.__init__')

    @staticmethod
    def _partes(ruta):
        raise NotImplementedError('Completa MiniFS._partes')

    def _padre_y_nombre(self, ruta):
        raise NotImplementedError('Completa MiniFS._padre_y_nombre')

    def _norm(self, ruta):
        raise NotImplementedError('Completa MiniFS._norm')

    def mkdir(self, ruta):
        raise NotImplementedError('Completa MiniFS.mkdir')

    def _liberar(self, bloques):
        raise NotImplementedError('Completa MiniFS._liberar')

    def escribir(self, ruta, datos):
        raise NotImplementedError('Completa MiniFS.escribir')

    def _inodo(self, ruta):
        raise NotImplementedError('Completa MiniFS._inodo')

    def leer(self, ruta):
        raise NotImplementedError('Completa MiniFS.leer')

    def listar(self, ruta):
        raise NotImplementedError('Completa MiniFS.listar')

    def borrar(self, ruta):
        raise NotImplementedError('Completa MiniFS.borrar')

    def stat(self, ruta):
        raise NotImplementedError('Completa MiniFS.stat')

    def bloques_libres(self):
        raise NotImplementedError('Completa MiniFS.bloques_libres')
