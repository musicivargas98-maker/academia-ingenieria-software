"""Lab 5 - Mensajeria y arquitectura orientada a eventos.

Cola con visibilidad/ack/DLQ (estilo SQS/RabbitMQ), log particionado con grupos de
consumidores (estilo Kafka), consumidor idempotente, patron Outbox sobre SQLite, saga con
compensaciones, reordenador por secuencia y almacen de eventos con concurrencia optimista.

Regla de oro: las colas reales entregan AL MENOS UNA VEZ. El 'exactamente una vez' se
construye con entrega repetida + consumidores idempotentes.
"""
import collections
import hashlib
import json
import math
import threading
import time
Entrega = collections.namedtuple('Entrega', 'id cuerpo intentos recibo')
ResultadoSaga = collections.namedtuple('ResultadoSaga', 'ok completados compensados error fallos_compensacion')

class ColaMensajes:
    """Cola FIFO con 'visibility timeout', confirmacion explicita y cola de mensajes muertos.

    * ``recibir`` entrega mensajes visibles (en orden de envio) y los OCULTA ``visibilidad`` segundos.
      Cada entrega incrementa ``intentos`` y crea un ``recibo`` nuevo.
    * ``confirmar(recibo)`` borra el mensaje (True). Un recibo viejo (el mensaje ya se re-entrego) o
      desconocido devuelve False.
    * Si el consumidor no confirma, al vencer la visibilidad el mensaje reaparece (al-menos-una-vez).
    * Un mensaje ya entregado ``max_entregas`` veces que vuelve a quedar visible se mueve a la
      cola de muertos (DLQ) en vez de entregarse otra vez.
    * ``enviar(cuerpo, dedup_id=...)`` ignora reenvios con el mismo ``dedup_id`` (devuelve el id original).
    """

    def __init__(self, visibilidad=30.0, max_entregas=3, reloj=time.monotonic):
        raise NotImplementedError('Completa ColaMensajes.__init__')

    def enviar(self, cuerpo, dedup_id=None):
        raise NotImplementedError('Completa ColaMensajes.enviar')

    def recibir(self, max_n=1):
        raise NotImplementedError('Completa ColaMensajes.recibir')

    def confirmar(self, recibo):
        raise NotImplementedError('Completa ColaMensajes.confirmar')

    def rechazar(self, recibo):
        """NACK: el mensaje vuelve a estar visible ya (cuenta como entrega hecha)."""
        raise NotImplementedError('Completa ColaMensajes.rechazar')

    def extender(self, recibo, segundos):
        """Alarga la invisibilidad (``ahora + segundos``) si el recibo sigue vigente y no ha vencido."""
        raise NotImplementedError('Completa ColaMensajes.extender')

    def pendientes(self):
        """Mensajes aun vivos (visibles + invisibles), sin contar los muertos."""
        raise NotImplementedError('Completa ColaMensajes.pendientes')

    def visibles(self):
        raise NotImplementedError('Completa ColaMensajes.visibles')

    def muertos(self):
        """Lista de ``(id, cuerpo, intentos)`` de la DLQ."""
        raise NotImplementedError('Completa ColaMensajes.muertos')

class LogParticionado:
    """Tema con ``n`` particiones; cada una es un log de solo-agregar con offsets 0, 1, 2...

    La particion de un mensaje con clave es ``int(sha256(str(clave))[:8]) % n``: todos los mensajes
    con la misma clave van a la misma particion y conservan su orden. Sin clave: round robin.
    """

    def __init__(self, n):
        raise NotImplementedError('Completa LogParticionado.__init__')

    def particion_de(self, clave):
        raise NotImplementedError('Completa LogParticionado.particion_de')

    def producir(self, clave, valor):
        """Agrega y devuelve ``(particion, offset)``."""
        raise NotImplementedError('Completa LogParticionado.producir')

    def leer(self, particion, offset, max_n=100):
        """Hasta ``max_n`` registros ``(offset, clave, valor)`` desde ``offset`` (inclusive)."""
        raise NotImplementedError('Completa LogParticionado.leer')

    def fin(self, particion):
        """Offset del PROXIMO registro (= cantidad de registros de la particion)."""
        raise NotImplementedError('Completa LogParticionado.fin')

class GrupoConsumidores:
    """Grupo con reparto de particiones y offsets confirmados (commit).

    Reparto: miembros ordenados; el miembro i recibe las particiones ``p`` con ``p % len(miembros) == i``.
    ``sondear`` lee desde la POSICION del grupo (que avanza al leer); ``commit`` fija el offset
    confirmado de las particiones del miembro. Cuando cambia la membresia (rebalanceo) la posicion
    vuelve al ultimo offset confirmado: lo leido pero no confirmado se REPROCESA (al-menos-una-vez).
    """

    def __init__(self, log, nombre='grupo'):
        raise NotImplementedError('Completa GrupoConsumidores.__init__')

    @property
    def miembros(self):
        raise NotImplementedError('Completa GrupoConsumidores.miembros')

    def unirse(self, miembro):
        raise NotImplementedError('Completa GrupoConsumidores.unirse')

    def salir(self, miembro):
        raise NotImplementedError('Completa GrupoConsumidores.salir')

    def asignacion(self, miembro):
        raise NotImplementedError('Completa GrupoConsumidores.asignacion')

    def sondear(self, miembro, max_n=100):
        """Registros ``(particion, offset, clave, valor)`` de las particiones del miembro, por particion."""
        raise NotImplementedError('Completa GrupoConsumidores.sondear')

    def commit(self, miembro):
        raise NotImplementedError('Completa GrupoConsumidores.commit')

    def confirmado(self, particion):
        raise NotImplementedError('Completa GrupoConsumidores.confirmado')

    def retraso(self):
        """'Lag': registros del tema aun no confirmados por el grupo."""
        raise NotImplementedError('Completa GrupoConsumidores.retraso')

class ConsumidorIdempotente:
    """Ejecuta ``procesar(payload)`` UNA sola vez por ``id`` aunque el mensaje llegue repetido.

    El id se registra DESPUES de procesar con exito: si ``procesar`` falla, la excepcion se propaga
    y un reintento volvera a procesarlo. Devuelve ``"procesado"`` o ``"duplicado"``.
    Entregas simultaneas del mismo id se serializan (el segundo ve el duplicado).
    """

    def __init__(self, procesar):
        raise NotImplementedError('Completa ConsumidorIdempotente.__init__')

    def manejar(self, id, payload):
        raise NotImplementedError('Completa ConsumidorIdempotente.manejar')

    def vistos(self):
        raise NotImplementedError('Completa ConsumidorIdempotente.vistos')

class ReordenadorSecuencia:
    """Entrega en orden y sin duplicados mensajes numerados 1, 2, 3... que llegan desordenados."""

    def __init__(self):
        raise NotImplementedError('Completa ReordenadorSecuencia.__init__')

    @property
    def siguiente(self):
        raise NotImplementedError('Completa ReordenadorSecuencia.siguiente')

    def pendientes(self):
        raise NotImplementedError('Completa ReordenadorSecuencia.pendientes')

    def recibir(self, seq, valor):
        """Devuelve la lista (posiblemente vacia) de valores que ya se pueden entregar en orden."""
        raise NotImplementedError('Completa ReordenadorSecuencia.recibir')

class Outbox:
    """Patron 'transactional outbox': el cambio de negocio y el evento se guardan en UNA transaccion.

    Un despachador aparte publica los eventos pendientes en orden. Si publicar falla, el evento
    sigue pendiente (se reintenta despues), asi que la entrega es al-menos-una-vez y NUNCA se pierde
    un evento aunque el proceso muera entre guardar y publicar (el problema de la 'doble escritura').
    """

    def __init__(self, conn):
        raise NotImplementedError('Completa Outbox.__init__')

    def ejecutar(self, negocio, tipo, payload):
        """``negocio(conn)`` y el INSERT del evento van en la misma transaccion (todo o nada)."""
        raise NotImplementedError('Completa Outbox.ejecutar')

    def pendientes(self):
        raise NotImplementedError('Completa Outbox.pendientes')

    def despachar(self, publicar, lote=100):
        """Publica hasta ``lote`` eventos en orden de id: ``publicar(id, tipo, payload)``.

        Marca cada uno como publicado SOLO despues de que ``publicar`` termine bien. Al primer fallo
        se detiene (para no reordenar) y propaga la excepcion. Devuelve cuantos publico.
        """
        raise NotImplementedError('Completa Outbox.despachar')

class Saga:
    """Orquestador de transaccion distribuida con compensaciones.

    ``pasos``: lista de ``(nombre, accion, compensacion)``; ambas reciben el ``contexto`` (dict).
    Si una accion falla, se ejecutan las compensaciones de los pasos YA completados, en orden inverso
    (el paso que fallo no se compensa: se asume atomico). Si una compensacion falla se anota y se
    continua con las demas. Devuelve ``ResultadoSaga(ok, completados, compensados, error, fallos_compensacion)``
    con los nombres; ``error`` es la excepcion que abortó (None si ok).
    """

    def __init__(self, pasos):
        raise NotImplementedError('Completa Saga.__init__')

    def ejecutar(self, contexto=None):
        raise NotImplementedError('Completa Saga.ejecutar')

class ConflictoVersion(Exception):
    """La version esperada del stream no coincide con la real (otro escritor se adelanto)."""

class AlmacenEventos:
    """Almacen de eventos de solo-agregar con concurrencia optimista por stream."""

    def __init__(self):
        raise NotImplementedError('Completa AlmacenEventos.__init__')

    def version(self, stream):
        raise NotImplementedError('Completa AlmacenEventos.version')

    def agregar(self, stream, version_esperada, evento):
        """Agrega ``evento`` si el stream tiene exactamente ``version_esperada`` eventos.

        Devuelve la nueva version. ``ConflictoVersion`` si no coincide.
        """
        raise NotImplementedError('Completa AlmacenEventos.agregar')

    def leer(self, stream, desde=0):
        raise NotImplementedError('Completa AlmacenEventos.leer')

    def reconstruir(self, stream, reductor, inicial):
        """Estado = plegado (fold) de los eventos: ``estado = reductor(estado, evento)``."""
        raise NotImplementedError('Completa AlmacenEventos.reconstruir')
