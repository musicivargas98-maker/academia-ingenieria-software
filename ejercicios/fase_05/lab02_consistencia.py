"""Lab 2 - Tiempo, causalidad, CRDTs y replicas con quorum.

Sin reloj de pared: el orden de los eventos se razona con relojes logicos. Los CRDT
convergen sin coordinacion porque su ``fusionar`` es conmutativo, asociativo e
idempotente (un semirreticulo). ``AlmacenQuorum`` simula R + W > N.
"""

class RelojLamport:
    """Reloj de Lamport: si a ocurre-antes que b, entonces T(a) < T(b) (no al reves)."""

    def __init__(self):
        raise NotImplementedError('Completa RelojLamport.__init__')

    def tick(self):
        """Evento local: suma 1 y devuelve el nuevo valor."""
        raise NotImplementedError('Completa RelojLamport.tick')

    def enviar(self):
        """Evento de envio: igual que ``tick``; el valor devuelto viaja en el mensaje."""
        raise NotImplementedError('Completa RelojLamport.enviar')

    def recibir(self, t):
        """Recepcion de un mensaje con marca ``t``: valor = max(valor, t) + 1."""
        raise NotImplementedError('Completa RelojLamport.recibir')

def vv_incrementar(vv, nodo):
    """Copia de ``vv`` con el contador de ``nodo`` +1 (no modifica el original)."""
    raise NotImplementedError('Completa vv_incrementar')

def vv_fusionar(a, b):
    """Maximo componente a componente (ausente = 0). Devuelve un dict nuevo."""
    raise NotImplementedError('Completa vv_fusionar')

def vv_comparar(a, b):
    """'igual', 'antes' (a -> b), 'despues' (b -> a) o 'concurrente'. Ausente = 0."""
    raise NotImplementedError('Completa vv_comparar')

def fusionar_hermanos(versiones):
    """Dada una lista de ``(vector, valor)``, descarta las versiones DOMINADAS por otra.

    Devuelve las versiones maximales (los 'hermanos' concurrentes que la aplicacion debe
    reconciliar), sin duplicados exactos, en el orden de aparicion.
    """
    raise NotImplementedError('Completa fusionar_hermanos')

class LWWRegistro:
    """Registro 'last writer wins': gana la marca (timestamp, id_nodo) mayor."""

    def __init__(self, nodo):
        raise NotImplementedError('Completa LWWRegistro.__init__')

    def asignar(self, valor, ts):
        """Escritura local con marca de tiempo ``ts``. Solo cambia si la marca nueva gana."""
        raise NotImplementedError('Completa LWWRegistro.asignar')

    def fusionar(self, otro):
        """Incorpora el estado de ``otro`` (queda con la mayor marca)."""
        raise NotImplementedError('Completa LWWRegistro.fusionar')

class GContador:
    """Contador de solo crecimiento: un casillero por nodo, el valor es la suma."""

    def __init__(self, nodo):
        raise NotImplementedError('Completa GContador.__init__')

    def incrementar(self, n=1):
        raise NotImplementedError('Completa GContador.incrementar')

    @property
    def valor(self):
        raise NotImplementedError('Completa GContador.valor')

    def fusionar(self, otro):
        raise NotImplementedError('Completa GContador.fusionar')

class PNContador:
    """Contador con incrementos y decrementos: dos G-Counters (positivos y negativos)."""

    def __init__(self, nodo):
        raise NotImplementedError('Completa PNContador.__init__')

    def incrementar(self, n=1):
        raise NotImplementedError('Completa PNContador.incrementar')

    def decrementar(self, n=1):
        raise NotImplementedError('Completa PNContador.decrementar')

    @property
    def valor(self):
        raise NotImplementedError('Completa PNContador.valor')

    def fusionar(self, otro):
        raise NotImplementedError('Completa PNContador.fusionar')

class ORSet:
    """Conjunto 'observed-remove' donde GANA LA ADICION concurrente.

    Cada ``agregar`` crea una etiqueta unica ``(nodo, n)``. ``quitar`` solo borra las
    etiquetas que ESE nodo ha observado (las guarda como lapidas). Una adicion concurrente
    produce una etiqueta que el borrado no conocia, asi que sobrevive a la fusion.
    """

    def __init__(self, nodo):
        raise NotImplementedError('Completa ORSet.__init__')

    def agregar(self, e):
        raise NotImplementedError('Completa ORSet.agregar')

    def quitar(self, e):
        """Borra las etiquetas observadas de ``e``. KeyError si ``e`` no esta presente."""
        raise NotImplementedError('Completa ORSet.quitar')

    def __contains__(self, e):
        raise NotImplementedError('Completa ORSet.__contains__')

    def elementos(self):
        raise NotImplementedError('Completa ORSet.elementos')

    def fusionar(self, otro):
        raise NotImplementedError('Completa ORSet.fusionar')

class SinQuorum(Exception):
    """No hay suficientes replicas disponibles para cumplir R o W."""

class AlmacenQuorum:
    """N replicas con lecturas de R y escrituras de W (R + W > N => lectura siempre fresca).

    Simulacion determinista del peor caso:
      * ``escribir`` entrega la version SOLO a las primeras ``w`` replicas disponibles
        (las demas aun no la han recibido).
      * ``leer`` consulta las ULTIMAS ``r`` replicas disponibles y devuelve el valor de mayor
        version entre las que respondieron. Con ``reparar=True`` (lectura con reparacion)
        escribe ese valor en las consultadas que estaban desactualizadas.
      * Las versiones salen de un contador global monotono (un 'reloj' perfecto).
    """

    def __init__(self, n, r, w):
        raise NotImplementedError('Completa AlmacenQuorum.__init__')

    @property
    def fuerte(self):
        """True si R + W > N (las lecturas ven la ultima escritura confirmada)."""
        raise NotImplementedError('Completa AlmacenQuorum.fuerte')

    def caer(self, i):
        raise NotImplementedError('Completa AlmacenQuorum.caer')

    def levantar(self, i):
        raise NotImplementedError('Completa AlmacenQuorum.levantar')

    def escribir(self, clave, valor):
        """Escribe en las primeras ``w`` replicas disponibles. SinQuorum si hay menos de ``w``."""
        raise NotImplementedError('Completa AlmacenQuorum.escribir')

    def leer(self, clave, reparar=True):
        """Valor mas reciente entre las ultimas ``r`` disponibles; None si ninguna lo tiene."""
        raise NotImplementedError('Completa AlmacenQuorum.leer')

    def replica(self, i):
        """Copia del contenido de la replica ``i`` (clave -> (version, valor))."""
        raise NotImplementedError('Completa AlmacenQuorum.replica')

    def anti_entropia(self):
        """Sincroniza las replicas DISPONIBLES: todas quedan con la version mayor de cada clave."""
        raise NotImplementedError('Completa AlmacenQuorum.anti_entropia')
