"""Lab 1 · Diseño mantenible: SOLID y patrones clásicos, con pruebas que los exigen.

Cada sección pide un patrón y los tests comprueban la **propiedad de diseño**
(no solo el resultado): por ejemplo, que puedas añadir un descuento NUEVO sin
modificar `calcular_total` (principio abierto/cerrado), o que `ServicioRegistro`
reciba sus dependencias por el constructor (inversión de dependencias).

Convenciones: los importes son enteros en **centavos** (nunca `float` para dinero).

Ejecuta los tests con:
    python -m unittest test_lab01_patrones_solid -v
"""
import time
from dataclasses import dataclass, field

class Descuento:
    """Interfaz: `aplicar(subtotal)` recibe centavos y devuelve el total a pagar en centavos."""

    def aplicar(self, subtotal):
        raise NotImplementedError('Completa Descuento.aplicar')

class SinDescuento(Descuento):
    """Devuelve el subtotal sin cambios."""

    def aplicar(self, subtotal):
        raise NotImplementedError('Completa SinDescuento.aplicar')

class Porcentaje(Descuento):
    """`Porcentaje(p)`: descuenta p % (0 ≤ p ≤ 100, si no ValueError).

    El importe descontado se redondea hacia ABAJO (a favor de la tienda):
    total = subtotal - subtotal * p // 100.
    """

    def __init__(self, porcentaje):
        raise NotImplementedError('Completa Porcentaje.__init__')

    def aplicar(self, subtotal):
        raise NotImplementedError('Completa Porcentaje.aplicar')

class MontoFijoSiSuperaMinimo(Descuento):
    """`MontoFijoSiSuperaMinimo(minimo, monto)`: si subtotal >= minimo resta `monto`
    (el total nunca baja de 0); si no, no cambia nada."""

    def __init__(self, minimo, monto):
        raise NotImplementedError('Completa MontoFijoSiSuperaMinimo.__init__')

    def aplicar(self, subtotal):
        raise NotImplementedError('Completa MontoFijoSiSuperaMinimo.aplicar')

class Combinado(Descuento):
    """`Combinado(*descuentos)`: los aplica EN ORDEN, cada uno sobre el resultado del anterior."""

    def __init__(self, *descuentos):
        raise NotImplementedError('Completa Combinado.__init__')

    def aplicar(self, subtotal):
        raise NotImplementedError('Completa Combinado.aplicar')

def calcular_total(lineas, descuento=None):
    """`lineas` es una lista de `(nombre, precio_centavos, cantidad)`.

    subtotal = Σ precio × cantidad; luego se aplica `descuento` (por defecto
    `SinDescuento`).  Cantidad ≤ 0 o precio < 0 → ValueError.
    Esta función NO debe conocer los tipos concretos de descuento.
    """
    raise NotImplementedError('Completa calcular_total')

class EventBus:
    """Publicador/suscriptor desacoplado.

    * `suscribir(evento, fn)` → devuelve una función `cancelar()` que quita ESA suscripción
      (llamarla dos veces es inofensivo).  `evento="*"` recibe todos los eventos.
    * `publicar(evento, **datos)`: llama `fn(evento, datos)` a los suscriptores del evento y
      luego a los de "*", en orden de suscripción.  Devuelve cuántos handlers terminaron
      sin error.  Si un handler lanza una excepción NO se interrumpe a los demás: la
      excepción se guarda en la lista `self.errores` como `(evento, excepcion)`.
    * Un handler puede cancelarse a sí mismo durante `publicar` sin romper la iteración.
    """

    def __init__(self):
        raise NotImplementedError('Completa EventBus.__init__')

    def suscribir(self, evento, fn):
        raise NotImplementedError('Completa EventBus.suscribir')

    def publicar(self, evento, **datos):
        raise NotImplementedError('Completa EventBus.publicar')

class Registro:
    """Registro de clases por nombre.

    * `@registro.registrar("email")` registra la clase decorada (y la devuelve intacta).
      Un nombre repetido → ValueError.
    * `crear(nombre, *args, **kwargs)` instancia la clase registrada; si no existe lanza
      `KeyError` cuyo mensaje incluye los nombres disponibles ordenados.
    * `nombres()` → lista ordenada.
    """

    def __init__(self):
        raise NotImplementedError('Completa Registro.__init__')

    def registrar(self, nombre):
        raise NotImplementedError('Completa Registro.registrar')

    def crear(self, nombre, *args, **kwargs):
        raise NotImplementedError('Completa Registro.crear')

    def nombres(self):
        raise NotImplementedError('Completa Registro.nombres')

@dataclass
class Usuario:
    email: str
    password_hash: str
    id: int = None

class EmailYaRegistrado(Exception):
    """Se intentó registrar un email que ya existe."""

class DatosInvalidos(Exception):
    """Email o contraseña inválidos."""

class RepoUsuariosMemoria:
    """Repositorio en memoria con ids autoincrementales desde 1.

    * `guardar(usuario)`: asigna `usuario.id` si es None y lo guarda (o reemplaza si ya existía);
      devuelve el usuario.
    * `obtener(id)` → Usuario o None.   * `buscar_por_email(email)` → Usuario o None.
    * `eliminar(id)` → True si existía.  * `listar()` → lista ordenada por id.
    """

    def __init__(self):
        raise NotImplementedError('Completa RepoUsuariosMemoria.__init__')

    def guardar(self, usuario):
        raise NotImplementedError('Completa RepoUsuariosMemoria.guardar')

    def obtener(self, id):
        raise NotImplementedError('Completa RepoUsuariosMemoria.obtener')

    def buscar_por_email(self, email):
        raise NotImplementedError('Completa RepoUsuariosMemoria.buscar_por_email')

    def eliminar(self, id):
        raise NotImplementedError('Completa RepoUsuariosMemoria.eliminar')

    def listar(self):
        raise NotImplementedError('Completa RepoUsuariosMemoria.listar')

class ServicioRegistro:
    """Caso de uso "registrar usuario" con TODAS sus dependencias inyectadas.

    `ServicioRegistro(repo, hasher, notificador)`:
      * `hasher(password) -> str`  * `notificador(email)` se llama tras guardar.
    `registrar(email, password)`:
      1. email se normaliza (`strip().lower()`) y debe contener exactamente una '@' con texto a
         ambos lados, si no `DatosInvalidos`.  La contraseña debe tener ≥ 8 caracteres.
      2. Si el email ya existe → `EmailYaRegistrado` (y NO se notifica).
      3. Guarda `Usuario(email, hasher(password))`, notifica y devuelve el usuario guardado.
    Si el notificador falla, el usuario YA queda guardado (la excepción se propaga).
    """

    def __init__(self, repo, hasher, notificador):
        raise NotImplementedError('Completa ServicioRegistro.__init__')

    def registrar(self, email, password):
        raise NotImplementedError('Completa ServicioRegistro.registrar')

@dataclass
class ResultadoPago:
    ok: bool
    referencia: str = None
    error: str = None

class AdaptadorPasarela:
    """Adapta una pasarela heredada a la interfaz limpia `cobrar(monto_centavos, tarjeta)`.

    La pasarela heredada expone `cobrar_centavos(tarjeta, monto) -> dict` con
    `{"codigo": "00", "ref": "..."}` en éxito o `{"codigo": "05"|"51"|..., "ref": None}` en fallo,
    y puede lanzar `TimeoutError`.  El adaptador:
      * valida `monto_centavos > 0` (ValueError),
      * devuelve `ResultadoPago(True, ref)` si el código es "00",
      * `ResultadoPago(False, None, "rechazado (<codigo>)")` si no,
      * y convierte `TimeoutError` en `ResultadoPago(False, None, "timeout")`.
    """

    def __init__(self, legado):
        raise NotImplementedError('Completa AdaptadorPasarela.__init__')

    def cobrar(self, monto_centavos, tarjeta):
        raise NotImplementedError('Completa AdaptadorPasarela.cobrar')

def reintentar(veces, excepciones=(Exception,), esperas=(), dormir=time.sleep):
    """Decorador: reintenta la función hasta `veces` intentos TOTALES si lanza una de `excepciones`.

    * Entre intentos llama `dormir(esperas[i])` (el i-ésimo fallo usa `esperas[i]`; si la lista
      es más corta se reutiliza el último valor; si está vacía no duerme).
    * Si se agotan los intentos relanza la ÚLTIMA excepción.
    * Excepciones que no están en `excepciones` se propagan de inmediato.
    * Conserva `__name__` y `__doc__` (usa `functools.wraps`).
    * `veces < 1` → ValueError al decorar.
    """
    raise NotImplementedError('Completa reintentar')

def memoizar_con_ttl(ttl, reloj=time.monotonic):
    """Decorador: cachea el resultado por argumentos posicionales hashables durante `ttl` segundos.

    El reloj es inyectable (para probar sin esperar).  La función decorada expone
    `invalidar()` que vacía la caché y `.llamadas` (cuántas veces se ejecutó la función real).
    """
    raise NotImplementedError('Completa memoizar_con_ttl')

@dataclass(frozen=True)
class Ok:
    valor: object

    def es_ok(self):
        raise NotImplementedError('Completa Ok.es_ok')

    def map(self, fn):
        raise NotImplementedError('Completa Ok.map')

    def and_then(self, fn):
        raise NotImplementedError('Completa Ok.and_then')

    def unwrap_or(self, defecto):
        raise NotImplementedError('Completa Ok.unwrap_or')

@dataclass(frozen=True)
class Err:
    error: object

    def es_ok(self):
        raise NotImplementedError('Completa Err.es_ok')

    def map(self, fn):
        raise NotImplementedError('Completa Err.map')

    def and_then(self, fn):
        raise NotImplementedError('Completa Err.and_then')

    def unwrap_or(self, defecto):
        raise NotImplementedError('Completa Err.unwrap_or')

def intentar(fn, *args, **kwargs):
    """Ejecuta `fn`; devuelve `Ok(resultado)` o `Err(excepcion)` (solo `Exception`, no `BaseException`)."""
    raise NotImplementedError('Completa intentar')
