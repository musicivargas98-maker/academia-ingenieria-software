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

class ContadorSeguro:
    """Contador compartido.

    * `incrementar(n=1)`: suma `n` de forma atómica; devuelve el valor nuevo.
    * `actualizar(fn)`: aplica ATÓMICAMENTE `valor = fn(valor)` (aunque `fn`
      tarde o ceda la CPU) y devuelve el valor nuevo.
    * `valor()`: lectura consistente.
    """

    def __init__(self, inicial=0):
        raise NotImplementedError('Completa ContadorSeguro.__init__')

    def incrementar(self, n=1):
        raise NotImplementedError('Completa ContadorSeguro.incrementar')

    def actualizar(self, fn):
        raise NotImplementedError('Completa ContadorSeguro.actualizar')

    def valor(self):
        raise NotImplementedError('Completa ContadorSeguro.valor')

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
        raise NotImplementedError('Completa BufferAcotado.__init__')

    def __len__(self):
        raise NotImplementedError('Completa BufferAcotado.__len__')

    def poner(self, x, timeout=None):
        raise NotImplementedError('Completa BufferAcotado.poner')

    def sacar(self, timeout=None):
        raise NotImplementedError('Completa BufferAcotado.sacar')

    def cerrar(self):
        raise NotImplementedError('Completa BufferAcotado.cerrar')

class Semaforo:
    """Semáforo contador construido con `Condition`.

    * `Semaforo(valor=1)`: valor < 0 → ValueError.
    * `adquirir(timeout=None)`: decrementa; bloquea si vale 0. Devuelve True,
      o False si `timeout` venció (sin consumir permiso).
    * `liberar()`: incrementa y despierta a un esperador.
    * Funciona como context manager (`with sem:`).
    """

    def __init__(self, valor=1):
        raise NotImplementedError('Completa Semaforo.__init__')

    def adquirir(self, timeout=None):
        raise NotImplementedError('Completa Semaforo.adquirir')

    def liberar(self):
        raise NotImplementedError('Completa Semaforo.liberar')

    def __enter__(self):
        raise NotImplementedError('Completa Semaforo.__enter__')

    def __exit__(self, *exc):
        raise NotImplementedError('Completa Semaforo.__exit__')

class LectoresEscritores:
    """Lock de lectura/escritura con PREFERENCIA DE ESCRITORES.

    * Varios lectores pueden estar dentro a la vez; un escritor está solo.
    * Si hay un escritor esperando, los lectores NUEVOS deben esperar
      (evita que los escritores mueran de inanición).
    * API: `adquirir_lectura()`, `liberar_lectura()`, `adquirir_escritura()`,
      `liberar_escritura()` y los context managers `lectura()` / `escritura()`.
    """

    def __init__(self):
        raise NotImplementedError('Completa LectoresEscritores.__init__')

    def adquirir_lectura(self):
        raise NotImplementedError('Completa LectoresEscritores.adquirir_lectura')

    def liberar_lectura(self):
        raise NotImplementedError('Completa LectoresEscritores.liberar_lectura')

    def adquirir_escritura(self):
        raise NotImplementedError('Completa LectoresEscritores.adquirir_escritura')

    def liberar_escritura(self):
        raise NotImplementedError('Completa LectoresEscritores.liberar_escritura')

    @contextmanager
    def lectura(self):
        raise NotImplementedError('Completa LectoresEscritores.lectura')

    @contextmanager
    def escritura(self):
        raise NotImplementedError('Completa LectoresEscritores.escritura')

class Futuro:
    """Resultado diferido de una tarea.

    * `resultado(timeout=None)`: bloquea hasta que la tarea termine; devuelve su
      valor o RE-LANZA la excepción que ella lanzó. `TimeoutError` si vence.
    * `listo()`: True si ya terminó.
    * Internamente los workers llaman a `_fijar(valor=..., error=...)`.
    """

    def __init__(self):
        raise NotImplementedError('Completa Futuro.__init__')

    def _fijar(self, valor=None, error=None):
        raise NotImplementedError('Completa Futuro._fijar')

    def listo(self):
        raise NotImplementedError('Completa Futuro.listo')

    def resultado(self, timeout=None):
        raise NotImplementedError('Completa Futuro.resultado')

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
        raise NotImplementedError('Completa PoolHilos.__init__')

    def _trabajar(self):
        raise NotImplementedError('Completa PoolHilos._trabajar')

    def enviar(self, fn, *args, **kwargs):
        raise NotImplementedError('Completa PoolHilos.enviar')

    def cerrar(self, esperar=True):
        raise NotImplementedError('Completa PoolHilos.cerrar')

    def __enter__(self):
        raise NotImplementedError('Completa PoolHilos.__enter__')

    def __exit__(self, *exc):
        raise NotImplementedError('Completa PoolHilos.__exit__')

def detectar_deadlock(posee, espera):
    """Detecta deadlock con el grafo de espera (wait-for graph).

    `posee`: `{recurso: proceso_que_lo_tiene}`; `espera`: `{proceso: recurso_que_pide}`.
    El proceso P espera a Q si P pide un recurso que tiene Q.  Devuelve la lista
    ORDENADA de todos los procesos que forman parte de algún ciclo
    (incluye el caso P pide un recurso que ya tiene P), o `[]` si no hay deadlock.
    Debe correr en tiempo lineal (cadenas de 20 000 procesos).
    """
    raise NotImplementedError('Completa detectar_deadlock')

def secuencia_segura(disponible, maximo, asignado):
    """Algoritmo del banquero (comprobación de estado seguro).

    `disponible`: lista con las unidades libres de cada tipo de recurso;
    `maximo[i]` y `asignado[i]`: listas por proceso.  Necesidad = máximo - asignado.
    En cada paso se elige el proceso NO terminado de MENOR ÍNDICE cuya necesidad
    cabe en lo disponible; al terminar devuelve sus recursos.  Devuelve la lista
    de índices en orden de finalización, o `None` si el estado es inseguro.
    No modifica sus argumentos.
    """
    raise NotImplementedError('Completa secuencia_segura')

def filosofos(n, comidas, al_comer=None, timeout=20):
    """Problema de los filósofos comensales SIN deadlock.

    Lanza `n` hilos; el filósofo `i` usa los tenedores `i` y `(i+1) % n` y come
    `comidas` veces.  Cada vez que tiene ambos tenedores llama a `al_comer(i)`
    (si se dio) y luego los suelta.  Evita el deadlock imponiendo un ORDEN
    GLOBAL de adquisición de los tenedores (siempre primero el de menor número).
    Devuelve la lista con cuántas veces comió cada filósofo.  Si los hilos no
    terminan en `timeout` segundos lanza `TimeoutError`.  `n < 2` → ValueError.
    """
    raise NotImplementedError('Completa filosofos')
