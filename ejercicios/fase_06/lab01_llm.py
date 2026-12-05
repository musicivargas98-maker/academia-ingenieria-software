"""Lab 1 - Ingenieria con LLMs sin red: RAG, evaluaciones, salidas estructuradas, costos, cache,
seguridad y agentes.

Ningun lab llama a una API real: el "modelo" es una funcion que recibes por parametro. Asi todo es
determinista y verificable; el mismo codigo sirve despues con un cliente real.
"""
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, OrderedDict

def tokenizar(texto):
    """Minusculas, sin acentos, palabras alfanumericas. ``"Canción, 2 veces!"`` -> ``["cancion","2","veces"]``."""
    raise NotImplementedError('Completa tokenizar')

def estimar_tokens(texto):
    """Heuristica de la industria: ~4 caracteres por token. 0 si esta vacio; si no, ``ceil(len/4)``."""
    raise NotImplementedError('Completa estimar_tokens')

def trocear(texto, tam, solape=0):
    """Parte ``texto`` en trozos de ``tam`` palabras que comparten ``solape`` palabras con el anterior.

    El ultimo trozo no se repite si ya quedo cubierto por el anterior. ``solape >= tam`` -> ValueError.
    Texto vacio -> ``[]``.
    """
    raise NotImplementedError('Completa trocear')

class BM25:
    """Ranking lexico BM25. ``idf = ln(1 + (N - n + 0.5) / (n + 0.5))``.

    ``score(d, q) = sum_t idf(t) * f * (k1 + 1) / (f + k1 * (1 - b + b * |d| / avgdl))``
    ``buscar`` devuelve ``[(indice, score)]`` con score > 0, de mayor a menor (empates: indice menor).

    Atributos que usan los tests: ``idf`` (dict termino -> idf), ``n`` (numero de documentos), ``avgdl`` y ``k1``/``b``.
    ``puntaje(i, consulta_tokens)`` es util como ayudante. Corpus vacio -> ``buscar`` devuelve ``[]``.
    """

    def __init__(self, documentos, k1=1.5, b=0.75):
        raise NotImplementedError('Completa BM25.__init__')

    def puntaje(self, i, consulta_tokens):
        raise NotImplementedError('Completa BM25.puntaje')

    def buscar(self, consulta, k=3):
        raise NotImplementedError('Completa BM25.buscar')

def embedding_hash(texto, dim=64):
    """Embedding de juguete: bolsa de palabras con *hashing trick*, normalizado a norma 1.

    Cada token suma +1 en la posicion ``sha256(token) % dim`` (signo = bit siguiente del hash: +1/-1).
    Texto sin tokens -> vector de ceros. Sirve para practicar; uno real captura sinonimos.
    """
    raise NotImplementedError('Completa embedding_hash')

def coseno(a, b):
    """Similitud coseno. Si alguno tiene norma 0 devuelve 0.0. Longitudes distintas -> ValueError."""
    raise NotImplementedError('Completa coseno')

class IndiceVectorial:
    """Indice de fuerza bruta: ``agregar(id, texto)`` y ``buscar(consulta, k)`` -> ``[(id, similitud)]``."""

    def __init__(self, dim=64):
        raise NotImplementedError('Completa IndiceVectorial.__init__')

    def agregar(self, id_, texto):
        raise NotImplementedError('Completa IndiceVectorial.agregar')

    def buscar(self, consulta, k=3):
        raise NotImplementedError('Completa IndiceVectorial.buscar')

def fusion_rrf(rankings, k=60):
    """Reciprocal Rank Fusion: cada lista aporta ``1 / (k + posicion)`` (posicion desde 1) a cada id.

    Devuelve ids ordenados por puntaje total descendente (empate: orden de primera aparicion).
    """
    raise NotImplementedError('Completa fusion_rrf')

def armar_contexto(fragmentos, presupuesto_tokens):
    """Numera fragmentos ``[1] texto`` en orden mientras quepan en el presupuesto.

    Un fragmento que no cabe se salta y se intenta con el siguiente (puede caber uno mas corto).
    Devuelve ``(contexto, indices_usados)``; el costo de cada uno es ``estimar_tokens(linea)`` (sin saltos).
    """
    raise NotImplementedError('Completa armar_contexto')

def precision_at_k(recuperados, relevantes, k):
    """Fraccion de los primeros ``k`` recuperados que son relevantes (divide entre ``k`` fijo). k<=0 -> ValueError."""
    raise NotImplementedError('Completa precision_at_k')

def recall_at_k(recuperados, relevantes, k):
    """Fraccion de los relevantes que aparecen en los primeros ``k``. Sin relevantes -> 1.0 (nada que perder)."""
    raise NotImplementedError('Completa recall_at_k')

def mrr(listas_recuperadas, listas_relevantes):
    """Media del inverso de la posicion del primer relevante (0 si no aparece). Listas vacias -> 0.0."""
    raise NotImplementedError('Completa mrr')

def coincidencia_exacta(pred, ref):
    """True si ``pred`` y ``ref`` son iguales tras normalizar (minusculas, sin acentos/puntuacion/articulos)."""
    raise NotImplementedError('Completa coincidencia_exacta')

def f1_tokens(pred, ref):
    """F1 sobre bolsas de tokens normalizados (estilo SQuAD). Ambos vacios -> 1.0; solo uno vacio -> 0.0."""
    raise NotImplementedError('Completa f1_tokens')

class SalidaInvalida(ValueError):
    """La salida del modelo no es JSON valido o no cumple el esquema."""

def extraer_json(texto):
    """Devuelve el primer objeto JSON ``{...}`` de ``texto`` (aunque venga dentro de un bloque de código Markdown
    o rodeado de charla). Si no hay ninguno que se pueda parsear -> ``SalidaInvalida``.
    Debe respetar llaves dentro de cadenas: ``'{"a": "}"}'`` es valido.
    """
    raise NotImplementedError('Completa extraer_json')

def validar_esquema(obj, esquema):
    """``esquema`` = ``{"campo": "str"|"int"|"float"|"bool"|"list"|"dict"}``; un ``?`` al final
    (``"int?"``) lo hace opcional. Devuelve ``obj`` si todo cumple; si no, ``SalidaInvalida`` con un mensaje
    que nombra el campo. ``bool`` no cuenta como ``int``. Campos extra se ignoran.
    """
    raise NotImplementedError('Completa validar_esquema')

def pedir_estructurado(llm, prompt, esquema, max_intentos=3):
    """Llama ``llm(prompt)`` y valida. Si falla, reintenta anadiendo al prompt el error:
    ``prompt + "\\n\\nError anterior: " + mensaje + "\\nResponde solo con JSON valido."``
    Tras ``max_intentos`` fallos relanza el ultimo ``SalidaInvalida``. Devuelve ``(objeto, intentos_usados)``.
    """
    raise NotImplementedError('Completa pedir_estructurado')

def calcular_costo(tokens_in, tokens_out, precio_in, precio_out):
    """Costo en dolares; precios por MILLON de tokens. Negativos -> ValueError."""
    raise NotImplementedError('Completa calcular_costo')

class PresupuestoExcedido(Exception):
    pass

class PresupuestoTokens:
    """Tope de gasto: ``gastar(n)`` suma; si superaria el limite lanza ``PresupuestoExcedido`` y NO suma."""

    def __init__(self, limite):
        raise NotImplementedError('Completa PresupuestoTokens.__init__')

    def gastar(self, n):
        raise NotImplementedError('Completa PresupuestoTokens.gastar')

    @property
    def restante(self):
        raise NotImplementedError('Completa PresupuestoTokens.restante')

class CacheSemantico:
    """Cache de respuestas por similitud: reutiliza la respuesta de un prompt *parecido*.

    ``buscar(prompt)`` devuelve la respuesta del guardado mas similar si su coseno >= ``umbral`` (cuenta
    ``aciertos``) o ``None`` (cuenta ``fallos``). Capacidad limitada con expulsion LRU: un acierto
    marca la entrada como recien usada.

    Atributos que usan los tests: ``entradas`` (``OrderedDict`` prompt -> (vector, respuesta); su ``len`` es el numero de
    entradas), ``aciertos`` y ``fallos``. Guardar dos veces el mismo prompt NO duplica la entrada.
    """

    def __init__(self, umbral=0.8, capacidad=100, dim=64):
        raise NotImplementedError('Completa CacheSemantico.__init__')

    def guardar(self, prompt, respuesta):
        raise NotImplementedError('Completa CacheSemantico.guardar')

    def buscar(self, prompt):
        raise NotImplementedError('Completa CacheSemantico.buscar')

def detectar_inyeccion(texto):
    """Nombres de las senales de *prompt injection* encontradas (en el orden de la tabla, sin repetir).

    Es una **defensa en profundidad parcial**: filtra lo obvio, no sustituye a aislar privilegios.
    """
    raise NotImplementedError('Completa detectar_inyeccion')

def envolver_documento(texto, etiqueta='documento'):
    """Marca ``texto`` como DATOS no confiables: ``<etiqueta>`` ... ``</etiqueta>``. Cualquier ``<`` ``>``
    del texto se escapa a ``&lt;`` ``&gt;`` para que no pueda cerrar la etiqueta.
    """
    raise NotImplementedError('Completa envolver_documento')

def censurar_pii(texto):
    """Reemplaza correos por ``[EMAIL]``, telefonos (9+ digitos, con espacios/guiones/+) por ``[TEL]`` y
    tarjetas de 16 digitos (con o sin separadores) por ``[TARJETA]``. Orden: tarjeta, email, telefono.
    """
    raise NotImplementedError('Completa censurar_pii')

class PasosAgotados(Exception):
    pass

class BucleDetectado(Exception):
    pass

class Agente:
    """Bucle ReAct minimo. ``llm(mensajes) -> str`` recibe la lista de ``(rol, texto)``.

    ``ejecutar(tarea)``: mensajes iniciales ``[("usuario", tarea)]``; en cada paso (hasta ``max_pasos``)
    llama al modelo y parsea:
      * final  -> devuelve ``(texto, traza)``.
      * accion -> si la herramienta no existe, la observacion es ``"ERROR: herramienta desconocida: x"``;
        si lanza excepcion, ``"ERROR: <mensaje>"``; si no, ``str(resultado)``. Se anade
        ``("modelo", salida)`` y ``("observacion", obs)``; ``traza`` lista ``(nombre, args, obs)``.
      * error de formato -> observacion con el mensaje (el modelo puede corregirse).
    Si la misma ``(nombre, args)`` se repite ``max_repeticiones`` veces -> ``BucleDetectado``.
    Si se agotan los pasos -> ``PasosAgotados``.
    """

    def __init__(self, llm, herramientas, max_pasos=8, max_repeticiones=3):
        raise NotImplementedError('Completa Agente.__init__')

    def ejecutar(self, tarea):
        raise NotImplementedError('Completa Agente.ejecutar')
