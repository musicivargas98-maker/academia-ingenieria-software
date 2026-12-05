"""Lab 3 - Consenso con Raft (nodo individual, sin red real).

Implementas UN nodo como maquina de estados pura y determinista: ``tick()`` representa el
paso del tiempo y ``recibir(msg)`` un mensaje de la red. Ambos devuelven la lista de
mensajes a enviar: ``[(destino, mensaje), ...]``. La red, las particiones y las caidas las
simula el arnes de los tests, asi puedes razonar (y depurar) paso a paso.

Mensajes (dicts; todos llevan ``tipo``, ``term`` y ``de``):

  PedirVoto       ultimo_idx, ultimo_term
  VotoResp        concedido
  AgregarEntradas prev_idx, prev_term, entradas=[(term, cmd), ...], commit
  AgregarResp     exito, match_idx

El log es una lista de ``(term, comando)``; el indice de Raft es 1-based
(el indice i vive en ``log[i - 1]``; el indice 0 significa "antes de la primera entrada").
"""

class NodoRaft:
    """Un servidor Raft.

    Estado persistente (sobrevive a ``reiniciar``): ``term``, ``voto``, ``log``.
    Estado volatil: ``estado`` ('seguidor' | 'candidato' | 'lider'), ``lider``,
    ``commit_index``, ``aplicados`` (comandos ya aplicados a la maquina de estados).

    ``timeout_eleccion()`` devuelve cuantos ticks esperar sin noticias del lider antes de
    postularse (aleatorio en la practica: rompe empates entre candidatos). ``latido`` es el
    intervalo (en ticks) entre AgregarEntradas vacios del lider.
    """

    def __init__(self, id, pares, timeout_eleccion, latido=2):
        raise NotImplementedError('Completa NodoRaft.__init__')

    def reiniciar(self):
        """Simula un reinicio del proceso: conserva term/voto/log y pierde lo volatil."""
        raise NotImplementedError('Completa NodoRaft.reiniciar')

    def tick(self):
        """Avanza un tick. El lider emite latidos; los demas se postulan al vencer su timeout."""
        raise NotImplementedError('Completa NodoRaft.tick')

    def proponer(self, comando):
        """Solo el lider acepta comandos: los agrega al log y devuelve su indice (None si no es lider).

        La replicacion ocurre en el siguiente latido; el comando se APLICA cuando se confirma.
        """
        raise NotImplementedError('Completa NodoRaft.proponer')

    def recibir(self, msg):
        """Procesa un mensaje y devuelve la lista de ``(destino, mensaje)`` a enviar."""
        raise NotImplementedError('Completa NodoRaft.recibir')
