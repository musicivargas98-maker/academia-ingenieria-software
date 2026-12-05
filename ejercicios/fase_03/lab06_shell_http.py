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

class ErrorSintaxis(Exception):
    """La línea de comandos está mal formada."""

@dataclass
class Comando:
    args: list
    entrada: str = None
    salida: str = None
    anexar: bool = False

@dataclass
class Linea:
    comandos: list = field(default_factory=list)
    fondo: bool = False

@dataclass
class Resultado:
    codigo: int
    salida: bytes = b''
    error: bytes = b''

def _expandir(texto, entorno):
    """Sustituye $VAR y ${VAR} (variable inexistente → cadena vacía)."""
    raise NotImplementedError('Completa _expandir')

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
    raise NotImplementedError('Completa tokenizar')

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
    raise NotImplementedError('Completa parsear')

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
        raise NotImplementedError('Completa Shell.__init__')

    def _ruta(self, nombre):
        raise NotImplementedError('Completa Shell._ruta')
    BUILTINS = ('cd', 'pwd', 'echo', 'export', 'exit')

    def _builtin(self, cmd):
        """Ejecuta un builtin y devuelve (codigo, salida_bytes, error_bytes)."""
        raise NotImplementedError('Completa Shell._builtin')

    def _abrir(self, nombre, modo):
        raise NotImplementedError('Completa Shell._abrir')

    def ejecutar(self, linea):
        raise NotImplementedError('Completa Shell.ejecutar')

    def _correr(self, parsed):
        raise NotImplementedError('Completa Shell._correr')

    def esperar_trabajos(self):
        raise NotImplementedError('Completa Shell.esperar_trabajos')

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
    raise NotImplementedError('Completa ruta_segura')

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

    def __init__(self, raiz, host='127.0.0.1', puerto=0, workers=4, timeout=2.0):
        raise NotImplementedError('Completa ServidorHTTP.__init__')

    def __enter__(self):
        raise NotImplementedError('Completa ServidorHTTP.__enter__')

    def __exit__(self, *exc):
        raise NotImplementedError('Completa ServidorHTTP.__exit__')

    def iniciar(self):
        raise NotImplementedError('Completa ServidorHTTP.iniciar')

    def detener(self):
        raise NotImplementedError('Completa ServidorHTTP.detener')

    def _aceptar(self):
        raise NotImplementedError('Completa ServidorHTTP._aceptar')

    def _leer_cabecera(self, conn):
        raise NotImplementedError('Completa ServidorHTTP._leer_cabecera')

    def _atender(self, conn):
        raise NotImplementedError('Completa ServidorHTTP._atender')

    def _responder(self, cabecera):
        raise NotImplementedError('Completa ServidorHTTP._responder')

    def _enviar(self, conn, codigo, cuerpo, cabeceras=None, solo_cabecera=False):
        raise NotImplementedError('Completa ServidorHTTP._enviar')
