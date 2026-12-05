# Soluciones de referencia — Fase 5

> **No mires esto antes de intentarlo.** Regla: 45 minutos de intento real por reto (en Raft, 90). Si te bloqueas, lee solo *Ideas clave*, vuelve a intentarlo y compara con el código al final.
>
> Cada bloque `python` bajo `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite completa, incluidas las simulaciones aleatorias del Lab 3 y las pruebas con hilos).

**Cómo estudiar una solución de sistemas distribuidos:** (1) ¿cuál es el **invariante de seguridad** (nunca pasa algo malo: dos líderes, perder un dato confirmado) y cuál el de **vivacidad** (eventualmente pasa algo bueno: se elige líder, se procesa el mensaje)? (2) ¿qué ocurre si **este** mensaje se pierde, se duplica o llega tarde? (3) ¿y si el proceso muere **justo aquí**? (4) ¿qué supone sobre los relojes? (5) ¿cuánto cuesta cuando los nodos se multiplican por 100? Anota tus respuestas en el Cuaderno Técnico de `index.html`.

**Alcance honesto:** los seis laboratorios son Python de biblioteca estándar y **simulan** los sistemas: no hay red, discos ni procesos reales. Eso permite pruebas deterministas y reproducibles, pero ningún laboratorio sustituye a desplegar el sistema real. El material de Docker, Kubernetes, Terraform, GitHub Actions, Nginx, Kafka/RabbitMQ y cloud de los módulos **no se ejecutó** en el entorno donde se construyó la academia (solo había Python): está marcado con ⚠️.


---

## Lab 1 — Particionado y balanceo de carga

**Ideas clave**
- **`hash()` de Python no sirve para repartir datos:** cambia entre procesos (`PYTHONHASHSEED`). `hash_estable` usa SHA-256, igual en cualquier máquina y versión; es la base de todo lo demás.
- **Por qué no `hash(k) % N`:** al pasar de 10 a 11 nodos cambia el destino de ~91 % de las claves (el test lo mide). Con un caché distribuido eso equivale a vaciarlo entero y tumbar la base de datos que había detrás.
- **Hash consistente:** nodos y claves viven en el mismo anillo; una clave pertenece al primer punto con posición ≥ su hash (dando la vuelta). Al agregar un nodo solo cambian las claves de **sus** arcos (~1/(N+1)) y *todas* se mueven hacia el nodo nuevo (el test lo comprueba). Con 1 punto por nodo el reparto es muy desigual; con 100–200 **nodos virtuales** la desviación baja a ~10–20 %.
- **Réplicas:** `nodos_para(clave, n)` recorre el anillo y salta puntos del mismo nodo físico: así no pones dos réplicas en la misma máquina. Si cae el primario, el siguiente de la lista es justo quien heredaría la clave: la lista de réplicas y el nuevo dueño **coinciden**.
- **Rendezvous (HRW):** cada nodo puntúa `hash(nodo|clave)` y gana el mayor. Sin estructura de datos, sin vnodos, reparto muy uniforme y la misma propiedad de mínimo movimiento; a cambio, cada búsqueda cuesta O(N) (el anillo cuesta O(log N)).
- **Filtro de Bloom:** `m = ⌈−n ln p / (ln 2)²⌉` bits y `k = round(m/n · ln 2)` hashes (para n = 1 000 y p = 1 % son 9 586 bits y 7 hashes: unos 1,2 kB frente a decenas de kB de un `set`). Nunca da falsos negativos; los falsos positivos se disparan si lo llenas más de su capacidad. Doble hashing (`h1 + i·h2`) simula k funciones con un solo SHA-256; `h2` se fuerza impar para que no se degenere.
- **Round robin ponderado suave (nginx):** sumar el peso a un contador por servidor, elegir el mayor y restarle el total produce `a a b a c a a` para pesos 5/1/1 en vez de `aaaaabc`: misma proporción, **sin ráfagas** sobre un solo servidor.
- **Menos conexiones:** correcto cuando las peticiones duran tiempos muy distintos (round robin ignora que un servidor lento acumula trabajo). `liberar` debe validar para no dejar contadores negativos.
- **Potencia de dos opciones:** con n servidores y n peticiones, elegir al azar uno solo da carga máxima ≈ ln n / ln ln n; mirar **dos** y quedarse con el menos cargado baja a ≈ ln ln n. Casi tan bueno como consultar todos y sin coordinación global (lo usan Envoy y los balanceadores modernos).

### Archivo: `lab01_particionado.py`
```python
"""Lab 1 - Particionado y balanceo de carga.

Hash consistente con nodos virtuales, hash de encuentro (rendezvous), filtro de Bloom
y tres balanceadores (round robin ponderado suave, menos conexiones, potencia de dos).

Nunca uses ``hash()`` de Python para repartir datos: cambia entre procesos
(PYTHONHASHSEED). Aqui todo usa ``hash_estable`` (SHA-256), igual en todas las maquinas.
"""
import bisect
import hashlib
import math
import random


def hash_estable(clave):
    """Entero de 64 bits determinista: primeros 8 bytes de SHA-256(clave en UTF-8), big-endian."""
    return int.from_bytes(hashlib.sha256(str(clave).encode("utf-8")).digest()[:8], "big")


def fraccion_reasignada(claves, antes, despues):
    """Fraccion (0..1) de ``claves`` cuyo destino cambia. ``antes``/``despues``: funciones clave->nodo."""
    claves = list(claves)
    if not claves:
        return 0.0
    return sum(1 for c in claves if antes(c) != despues(c)) / len(claves)


class AnilloHash:
    """Hash consistente con ``vnodos`` puntos virtuales por nodo.

    Cada nodo ocupa ``vnodos`` posiciones del anillo: ``hash_estable(f"{nodo}#{i}")``.
    Una clave pertenece al primer punto con posicion >= hash(clave) (dando la vuelta al final).
    Agregar o quitar un nodo solo mueve las claves de sus propios arcos.
    """

    def __init__(self, nodos=(), vnodos=100):
        if vnodos < 1:
            raise ValueError("vnodos debe ser >= 1")
        self.vnodos = vnodos
        self._puntos = []          # posiciones ordenadas
        self._duenos = {}          # posicion -> nodo
        self._nodos = []           # nodos en orden de alta
        for n in nodos:
            self.agregar(n)

    @property
    def nodos(self):
        return sorted(self._nodos)

    def __len__(self):
        return len(self._nodos)

    def agregar(self, nodo):
        """Agrega un nodo. ValueError si ya existe."""
        if nodo in self._nodos:
            raise ValueError(f"el nodo {nodo!r} ya existe")
        self._nodos.append(nodo)
        for i in range(self.vnodos):
            pos = hash_estable(f"{nodo}#{i}")
            if pos in self._duenos:          # colision de 64 bits: absurdamente rara; se ignora ese punto
                continue
            self._duenos[pos] = nodo
            bisect.insort(self._puntos, pos)

    def quitar(self, nodo):
        """Quita un nodo. KeyError si no existe."""
        if nodo not in self._nodos:
            raise KeyError(nodo)
        self._nodos.remove(nodo)
        quitar = {p for p, n in self._duenos.items() if n == nodo}
        for p in quitar:
            del self._duenos[p]
        self._puntos = [p for p in self._puntos if p not in quitar]

    def nodo_para(self, clave):
        """Nodo responsable de ``clave``. LookupError si el anillo esta vacio."""
        if not self._puntos:
            raise LookupError("anillo vacio")
        i = bisect.bisect_left(self._puntos, hash_estable(clave))
        if i == len(self._puntos):
            i = 0
        return self._duenos[self._puntos[i]]

    def nodos_para(self, clave, n):
        """Lista de hasta ``n`` nodos FISICOS distintos, recorriendo el anillo desde la clave.

        El primero coincide con ``nodo_para``. Sirve para elegir las replicas.
        """
        if not self._puntos:
            raise LookupError("anillo vacio")
        n = min(n, len(self._nodos))
        i = bisect.bisect_left(self._puntos, hash_estable(clave))
        resultado = []
        total = len(self._puntos)
        for paso in range(total):
            nodo = self._duenos[self._puntos[(i + paso) % total]]
            if nodo not in resultado:
                resultado.append(nodo)
                if len(resultado) == n:
                    break
        return resultado


def rendezvous(clave, nodos, n=1):
    """Hash de encuentro (HRW): los ``n`` nodos con mayor ``hash_estable(f"{nodo}|{clave}")``.

    Empates (casi imposibles) se resuelven por nombre. Devuelve una lista ordenada de mayor a menor.
    Quitar un nodo solo reasigna las claves que lo tenian como primero.
    """
    puntuados = sorted(nodos, key=lambda nodo: (-hash_estable(f"{nodo}|{clave}"), str(nodo)))
    return puntuados[:n]


class FiltroBloom:
    """Conjunto probabilistico: sin falsos negativos y con falsos positivos acotados.

    ``tamano_optimo(n, p)`` -> (m bits, k hashes) con m = ceil(-n ln p / ln(2)^2) y
    k = round(m/n * ln 2), minimo 1. Los k indices salen de doble hashing:
    ``(h1 + i*h2) % m`` con h1/h2 las dos mitades de un SHA-256.
    """

    def __init__(self, capacidad, tasa_error=0.01):
        if capacidad < 1:
            raise ValueError("capacidad debe ser >= 1")
        if not 0 < tasa_error < 1:
            raise ValueError("tasa_error debe estar en (0, 1)")
        self.capacidad = capacidad
        self.tasa_error = tasa_error
        self.m, self.k = self.tamano_optimo(capacidad, tasa_error)
        self._bits = bytearray((self.m + 7) // 8)
        self._n = 0

    @staticmethod
    def tamano_optimo(n, p):
        m = math.ceil(-n * math.log(p) / (math.log(2) ** 2))
        k = max(1, round(m / n * math.log(2)))
        return m, k

    def _indices(self, elemento):
        d = hashlib.sha256(str(elemento).encode("utf-8")).digest()
        h1 = int.from_bytes(d[:16], "big")
        h2 = int.from_bytes(d[16:], "big") | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def agregar(self, elemento):
        for ix in self._indices(elemento):
            self._bits[ix >> 3] |= 1 << (ix & 7)
        self._n += 1

    def __contains__(self, elemento):
        return all(self._bits[ix >> 3] & (1 << (ix & 7)) for ix in self._indices(elemento))

    def __len__(self):
        """Cantidad de llamadas a ``agregar`` (no cuenta duplicados con exactitud)."""
        return self._n

    def tasa_estimada(self):
        """Tasa de falsos positivos actual: (1 - e^(-k n / m))^k."""
        return (1 - math.exp(-self.k * self._n / self.m)) ** self.k


class RoundRobinPonderado:
    """Round robin ponderado SUAVE (el de nginx).

    En cada eleccion: ``actual[s] += peso[s]`` para todos, gana el mayor ``actual``
    (empate: el primero en el orden dado) y el ganador resta ``total``.
    Reparte en proporcion a los pesos SIN rafagas: con pesos 5/1/1 produce a a b a c a a.
    """

    def __init__(self, pesos):
        if not pesos:
            raise ValueError("se necesita al menos un servidor")
        if any(p <= 0 or int(p) != p for p in pesos.values()):
            raise ValueError("los pesos deben ser enteros positivos")
        self._pesos = dict(pesos)
        self._actual = {s: 0 for s in pesos}
        self._total = sum(pesos.values())

    def siguiente(self):
        for s, p in self._pesos.items():
            self._actual[s] += p
        elegido = max(self._actual, key=lambda s: self._actual[s])   # max devuelve el primero en empates
        self._actual[elegido] -= self._total
        return elegido


class MenosConexiones:
    """Balanceador 'least connections': elige el servidor con menos conexiones activas."""

    def __init__(self, servidores):
        if not servidores:
            raise ValueError("se necesita al menos un servidor")
        self._activas = {s: 0 for s in servidores}

    def adquirir(self):
        """Elige el menos cargado (empate: el primero), suma una conexion y lo devuelve."""
        s = min(self._activas, key=lambda x: self._activas[x])
        self._activas[s] += 1
        return s

    def liberar(self, servidor):
        """Cierra una conexion. KeyError si no existe; ValueError si no tenia ninguna."""
        if servidor not in self._activas:
            raise KeyError(servidor)
        if self._activas[servidor] == 0:
            raise ValueError(f"{servidor!r} no tiene conexiones activas")
        self._activas[servidor] -= 1

    def activas(self, servidor):
        return self._activas[servidor]


class PotenciaDeDos:
    """'Power of two choices': mira DOS servidores al azar y usa el menos cargado.

    Con n servidores y n pedidos, la carga maxima baja de ~ln n / ln ln n (una opcion
    al azar) a ~ln ln n (dos opciones). Es casi tan bueno como mirar todos, sin coordinar.
    """

    def __init__(self, servidores, rnd=None):
        if len(servidores) < 2:
            raise ValueError("se necesitan al menos 2 servidores")
        self._servidores = list(servidores)
        self._carga = {s: 0 for s in self._servidores}
        self._rnd = rnd or random.Random()

    def asignar(self):
        a, b = self._rnd.sample(self._servidores, 2)
        elegido = a if self._carga[a] <= self._carga[b] else b
        self._carga[elegido] += 1
        return elegido

    def carga(self):
        return dict(self._carga)
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `AnilloHash.nodo_para` | O(log(N·v)) | O(N·v) | búsqueda binaria sobre los puntos |
| `AnilloHash.agregar` / `quitar` | O(v · N·v) en esta versión | | `insort` y reconstrucción de la lista; en producción se usa un árbol balanceado |
| `AnilloHash.nodos_para(c, r)` | O(log(N·v) + saltos) | | los saltos son pocos si v es grande |
| `rendezvous` | O(N log N) (ordena) / O(N) con `max` si n = 1 | O(1) | |
| `FiltroBloom.agregar` / `in` | O(k) | O(m) bits | independiente de cuántos elementos haya |
| `RoundRobinPonderado.siguiente` | O(S) | O(S) | S = servidores |
| `MenosConexiones.adquirir` | O(S) | O(S) | con un heap sería O(log S) |
| `PotenciaDeDos.asignar` | O(1) | O(S) | por eso escala a miles de servidores |


---

## Lab 2 — Tiempo, CRDTs y quórums

**Ideas clave**
- **No existe un «ahora» global:** los relojes de pared se desvían y los mensajes tardan. Lo que sí se puede razonar es la **causalidad** (a pudo influir en b). Lamport: `recibir(t) = max(local, t) + 1` garantiza *a → b ⇒ T(a) < T(b)*, pero **no** al revés: `T(a) < T(b)` no implica que a ocurriera antes (el test `no_implica_causalidad_inversa` lo muestra).
- **Vectores de versiones:** un contador por nodo. `a ≤ b` si todos los componentes de a ≤ b; si ninguno domina al otro son **concurrentes** (ahí es donde un sistema debe elegir o fusionar). Es un orden **parcial**: los tests comprueban antisimetría y transitividad con datos aleatorios. Ausente = 0 (por eso `{}` y `{"a": 0}` son iguales).
- **Hermanos (siblings) estilo Dynamo:** dos escrituras concurrentes sobre la misma clave no se pueden ordenar. `fusionar_hermanos` descarta las versiones dominadas y devuelve las maximales: la aplicación decide (p. ej. unir dos carritos de compra). Quien resuelve sube el vector con `vv_fusionar` + incremento y esa versión domina a las dos.
- **LWW (last writer wins):** simple, pero **pierde escrituras** si los relojes difieren (el test `lww_pierde_escrituras_concurrentes` es una propiedad, no un bug). La marca `(timestamp, id_nodo)` rompe empates de forma determinista: sin eso dos réplicas podrían quedar con valores distintos para siempre.
- **CRDT = semirretículo:** `fusionar` debe ser **conmutativo, asociativo e idempotente**. Entonces el orden, la repetición y la pérdida de mensajes de gossip no importan: todas las réplicas convergen. Los tests mezclan operaciones y fusiones en orden aleatorio y comprueban que todas llegan al mismo valor.
- **G-Counter / PN-Counter:** un casillero por nodo (un nodo solo escribe el suyo) y la fusión toma el máximo de cada casillero; la suma da el valor. Un contador que decrece necesita **dos** G-Counters (altas y bajas): restar sobre el mismo casillero rompería la monotonía y, con ella, la fusión.
- **OR-Set (observed-remove):** cada alta crea una etiqueta única `(nodo, n)`; `quitar` solo borra las etiquetas **observadas**. Si otro nodo agrega el mismo elemento en paralelo, su etiqueta nueva sobrevive: **gana la adición concurrente**. Sin etiquetas únicas el borrado «gana» a ciegas y se pierden altas legítimas.
- **Quórums:** con N réplicas, escribir en W y leer de R garantiza ver la última escritura si **R + W > N** (dos subconjuntos de ese tamaño siempre se solapan por el principio del palomar), **sin importar cuáles** nodos estén caídos: el test lo comprueba con caídas aleatorias. Con R = W = 1 el test construye la lectura obsoleta determinista. Elegir R y W es elegir latencia y disponibilidad: W = N, R = 1 lee rápido pero no tolera ninguna caída al escribir.
- **Reparación en lectura y anti-entropía:** al leer, las réplicas consultadas que tenían una versión vieja se actualizan (barato, oportunista); `anti_entropia` sincroniza en segundo plano lo que nadie lee. Una escritura que no alcanza W falla **sin dejar rastro** (ni consume versión): no hay «escrituras a medias» observables.

### Archivo: `lab02_consistencia.py`
```python
"""Lab 2 - Tiempo, causalidad, CRDTs y replicas con quorum.

Sin reloj de pared: el orden de los eventos se razona con relojes logicos. Los CRDT
convergen sin coordinacion porque su ``fusionar`` es conmutativo, asociativo e
idempotente (un semirreticulo). ``AlmacenQuorum`` simula R + W > N.
"""


# ---------------------------------------------------------------- relojes logicos
class RelojLamport:
    """Reloj de Lamport: si a ocurre-antes que b, entonces T(a) < T(b) (no al reves)."""

    def __init__(self):
        self.valor = 0

    def tick(self):
        """Evento local: suma 1 y devuelve el nuevo valor."""
        self.valor += 1
        return self.valor

    def enviar(self):
        """Evento de envio: igual que ``tick``; el valor devuelto viaja en el mensaje."""
        return self.tick()

    def recibir(self, t):
        """Recepcion de un mensaje con marca ``t``: valor = max(valor, t) + 1."""
        self.valor = max(self.valor, t) + 1
        return self.valor


def vv_incrementar(vv, nodo):
    """Copia de ``vv`` con el contador de ``nodo`` +1 (no modifica el original)."""
    nuevo = dict(vv)
    nuevo[nodo] = nuevo.get(nodo, 0) + 1
    return nuevo


def vv_fusionar(a, b):
    """Maximo componente a componente (ausente = 0). Devuelve un dict nuevo."""
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in set(a) | set(b)}


def vv_comparar(a, b):
    """'igual', 'antes' (a -> b), 'despues' (b -> a) o 'concurrente'. Ausente = 0."""
    claves = set(a) | set(b)
    menor = any(a.get(k, 0) < b.get(k, 0) for k in claves)
    mayor = any(a.get(k, 0) > b.get(k, 0) for k in claves)
    if menor and mayor:
        return "concurrente"
    if menor:
        return "antes"
    if mayor:
        return "despues"
    return "igual"


def fusionar_hermanos(versiones):
    """Dada una lista de ``(vector, valor)``, descarta las versiones DOMINADAS por otra.

    Devuelve las versiones maximales (los 'hermanos' concurrentes que la aplicacion debe
    reconciliar), sin duplicados exactos, en el orden de aparicion.
    """
    resultado = []
    for i, (vv, valor) in enumerate(versiones):
        dominada = any(vv_comparar(vv, otro) == "antes" for j, (otro, _) in enumerate(versiones) if j != i)
        if dominada:
            continue
        if any(vv_comparar(vv, r) == "igual" and valor == rv for r, rv in resultado):
            continue
        resultado.append((dict(vv), valor))
    return resultado


# ---------------------------------------------------------------------- CRDTs
class LWWRegistro:
    """Registro 'last writer wins': gana la marca (timestamp, id_nodo) mayor."""

    def __init__(self, nodo):
        self.nodo = nodo
        self._marca = (-1, "")
        self.valor = None

    def asignar(self, valor, ts):
        """Escritura local con marca de tiempo ``ts``. Solo cambia si la marca nueva gana."""
        marca = (ts, self.nodo)
        if marca > self._marca:
            self._marca = marca
            self.valor = valor

    def fusionar(self, otro):
        """Incorpora el estado de ``otro`` (queda con la mayor marca)."""
        if otro._marca > self._marca:
            self._marca = otro._marca
            self.valor = otro.valor


class GContador:
    """Contador de solo crecimiento: un casillero por nodo, el valor es la suma."""

    def __init__(self, nodo):
        self.nodo = nodo
        self._c = {}

    def incrementar(self, n=1):
        if n < 0:
            raise ValueError("un G-Counter no puede decrecer")
        self._c[self.nodo] = self._c.get(self.nodo, 0) + n

    @property
    def valor(self):
        return sum(self._c.values())

    def fusionar(self, otro):
        for k, v in otro._c.items():
            self._c[k] = max(self._c.get(k, 0), v)


class PNContador:
    """Contador con incrementos y decrementos: dos G-Counters (positivos y negativos)."""

    def __init__(self, nodo):
        self.nodo = nodo
        self._p = GContador(nodo)
        self._n = GContador(nodo)

    def incrementar(self, n=1):
        self._p.incrementar(n)

    def decrementar(self, n=1):
        self._n.incrementar(n)

    @property
    def valor(self):
        return self._p.valor - self._n.valor

    def fusionar(self, otro):
        self._p.fusionar(otro._p)
        self._n.fusionar(otro._n)


class ORSet:
    """Conjunto 'observed-remove' donde GANA LA ADICION concurrente.

    Cada ``agregar`` crea una etiqueta unica ``(nodo, n)``. ``quitar`` solo borra las
    etiquetas que ESE nodo ha observado (las guarda como lapidas). Una adicion concurrente
    produce una etiqueta que el borrado no conocia, asi que sobrevive a la fusion.
    """

    def __init__(self, nodo):
        self.nodo = nodo
        self._contador = 0
        self._altas = {}            # elemento -> set de etiquetas
        self._lapidas = set()       # etiquetas borradas

    def agregar(self, e):
        self._contador += 1
        self._altas.setdefault(e, set()).add((self.nodo, self._contador))

    def quitar(self, e):
        """Borra las etiquetas observadas de ``e``. KeyError si ``e`` no esta presente."""
        if e not in self:
            raise KeyError(e)
        self._lapidas |= self._altas[e]

    def __contains__(self, e):
        return bool(self._altas.get(e, set()) - self._lapidas)

    def elementos(self):
        return {e for e in self._altas if e in self}

    def fusionar(self, otro):
        for e, tags in otro._altas.items():
            self._altas.setdefault(e, set()).update(tags)
        self._lapidas |= otro._lapidas


# ----------------------------------------------------------- replicas con quorum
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
        if n < 1 or not (1 <= r <= n) or not (1 <= w <= n):
            raise ValueError("se requiere 1 <= r, w <= n")
        self.n, self.r, self.w = n, r, w
        self._replicas = [dict() for _ in range(n)]   # clave -> (version, valor)
        self._caidas = set()
        self._version = 0

    @property
    def fuerte(self):
        """True si R + W > N (las lecturas ven la ultima escritura confirmada)."""
        return self.r + self.w > self.n

    def caer(self, i):
        self._caidas.add(i)

    def levantar(self, i):
        self._caidas.discard(i)

    def _disponibles(self):
        return [i for i in range(self.n) if i not in self._caidas]

    def escribir(self, clave, valor):
        """Escribe en las primeras ``w`` replicas disponibles. SinQuorum si hay menos de ``w``."""
        vivas = self._disponibles()
        if len(vivas) < self.w:
            raise SinQuorum(f"escritura: {len(vivas)} disponibles < W={self.w}")
        self._version += 1
        for i in vivas[: self.w]:
            self._replicas[i][clave] = (self._version, valor)
        return self._version

    def leer(self, clave, reparar=True):
        """Valor mas reciente entre las ultimas ``r`` disponibles; None si ninguna lo tiene."""
        vivas = self._disponibles()
        if len(vivas) < self.r:
            raise SinQuorum(f"lectura: {len(vivas)} disponibles < R={self.r}")
        consultadas = vivas[-self.r:]
        respuestas = [self._replicas[i].get(clave) for i in consultadas]
        validas = [x for x in respuestas if x is not None]
        if not validas:
            return None
        mejor = max(validas, key=lambda x: x[0])
        if reparar:
            for i in consultadas:
                actual = self._replicas[i].get(clave)
                if actual is None or actual[0] < mejor[0]:
                    self._replicas[i][clave] = mejor
        return mejor[1]

    def replica(self, i):
        """Copia del contenido de la replica ``i`` (clave -> (version, valor))."""
        return dict(self._replicas[i])

    def anti_entropia(self):
        """Sincroniza las replicas DISPONIBLES: todas quedan con la version mayor de cada clave."""
        vivas = self._disponibles()
        mejor = {}
        for i in vivas:
            for k, (v, val) in self._replicas[i].items():
                if k not in mejor or v > mejor[k][0]:
                    mejor[k] = (v, val)
        for i in vivas:
            self._replicas[i].update(mejor)
```

**Complejidad**

| Elemento | Tiempo | Notas |
|---|---|---|
| `RelojLamport.*` | O(1) | |
| `vv_comparar` / `vv_fusionar` | O(n) | n = nodos que han escrito (crece: en producción se podan los vectores) |
| `fusionar_hermanos` | O(h² · n) | h = versiones |
| `GContador.fusionar` / `PNContador` | O(n) | n = nodos |
| `ORSet.fusionar` | O(etiquetas) | las lápidas crecen sin límite: se necesita recolección de basura causal |
| `AlmacenQuorum.escribir` / `leer` | O(N) | |
| `anti_entropia` | O(N · claves) | en la práctica con árboles de Merkle para comparar sin enviar todo |


---

## Lab 3 — Consenso con Raft

**Ideas clave**
- **Qué resuelve:** que N servidores acuerden **una secuencia de comandos** (el log) aunque algunos caigan o la red se parta, mientras haya mayoría. Es lo que hay debajo de etcd (y, por tanto, de Kubernetes), Consul y CockroachDB.
- **Tres papeles, un solo término (`term`):** el término es un reloj lógico de elecciones. Toda regla empieza por «si veo un término mayor, me actualizo y paso a seguidor» (`_bajar`): así un líder viejo que reaparece se rinde sin necesidad de coordinación.
- **Elecciones:** cada seguidor tiene un temporizador **aleatorio** (el `timeout_eleccion` inyectado). El primero que vence sube el término, vota por sí mismo y pide votos. Un nodo vota **una sola vez por término** (`voto`, persistente: si lo olvidara al reiniciar podría votar por dos candidatos y habría dos líderes) y solo por candidatos cuyo log esté **al menos tan al día** como el suyo: se compara primero el término de la última entrada y luego la longitud (un log más largo pero de un término viejo **pierde**).
- **Mayoría = ⌊N/2⌋ + 1:** dos mayorías cualesquiera se solapan en al menos un nodo; de ahí sale la seguridad (no puede haber dos líderes en un término ni perderse lo confirmado). Con 5 nodos se toleran 2 caídas; con 4 solo 1 (por eso se usan números impares).
- **Replicación:** el líder envía `AgregarEntradas(prev_idx, prev_term, entradas, commit)`. El seguidor acepta solo si **tiene** la entrada `prev_idx` con ese término (comprobación de consistencia). Si no, responde con una pista y el líder retrocede `siguiente[p]`; con ello el log del seguidor converge por inducción.
- **Truncar solo ante conflicto:** una entrada existente se borra (junto con todo lo posterior) únicamente si su **término difiere** de la entrante. Un mensaje viejo o duplicado que traiga menos entradas NO debe truncar lo ya replicado (el test `mensaje_viejo_no_trunca…` ataca justo ese error clásico).
- **Cuándo se confirma (commit):** cuando una entrada está en la mayoría **y es del término actual** del líder. La Figura 8 del paper muestra por qué: una entrada de un término anterior replicada en mayoría aún puede ser sobrescrita por otro líder; solo al confirmar una entrada del término actual se confirma, por arrastre, todo lo anterior. Los tests incluyen ese escenario y un **mutante** (quitar la comprobación) lo rompe.
- **Persistente vs. volátil:** `term`, `voto` y `log` sobreviven a un reinicio; `commit_index`, `aplicados` y el rol no (se reconstruyen: el líder vuelve a informar el `commit`). `reiniciar()` modela eso.
- **Trampa de liveness:** sin una entrada **nueva** del término actual (el «no-op» que los Raft reales agregan al ser elegidos), un líder no confirma lo heredado ni pisa los sufijos divergentes de algún seguidor. Los tests de recuperación proponen un comando tras sanar la red por esa razón. Es un buen ejercicio extra: agrega el no-op y observa qué tests cambian.
- **Cómo se prueba un algoritmo distribuido:** el arnés de los tests es una **simulación determinista** (red con cola, caídas, particiones, pérdida de mensajes, semillas fijas) que verifica en **cada tick** cuatro invariantes: un líder por término, *Log Matching*, lo confirmado nunca cambia (ni diverge entre nodos) y *Leader Completeness*. Se ejecutan 48 escenarios aleatorios con caos (25 de 5 nodos, 15 de 3 nodos y 8 de recuperación); además se verificó con **mutantes** (votar sin comparar logs, mayoría de ⌊N/2⌋, confirmar términos viejos, truncar siempre, votar dos veces): cada uno hace fallar la suite.

### Archivo: `lab03_raft.py`
```python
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
        self.id = id
        self.pares = list(pares)
        self.timeout_eleccion = timeout_eleccion
        self.latido = latido
        self.term = 0
        self.voto = None
        self.log = []
        self.estado = "seguidor"
        self.lider = None
        self.commit_index = 0
        self.aplicados = []
        self._reiniciar_temporizadores()
        self._votos = set()
        self._siguiente = {}
        self._match = {}

    # ----------------------------------------------------------- utilidades
    def _reiniciar_temporizadores(self):
        self._espera = 0
        self._limite = self.timeout_eleccion()
        self._desde_latido = 0

    def _mayoria(self):
        return (len(self.pares) + 1) // 2 + 1

    def _ultimo(self):
        """(indice, term) de la ultima entrada del log; (0, 0) si esta vacio."""
        return (len(self.log), self.log[-1][0]) if self.log else (0, 0)

    def _aplicar(self):
        while len(self.aplicados) < self.commit_index:
            self.aplicados.append(self.log[len(self.aplicados)][1])

    def _bajar(self, term):
        """Adopta un term mayor: pasa a seguidor y olvida el voto."""
        self.term = term
        self.voto = None
        self.estado = "seguidor"
        self.lider = None
        self._votos = set()

    # ----------------------------------------------------------- API publica
    def reiniciar(self):
        """Simula un reinicio del proceso: conserva term/voto/log y pierde lo volatil."""
        self.estado = "seguidor"
        self.lider = None
        self.commit_index = 0
        self.aplicados = []
        self._votos = set()
        self._siguiente = {}
        self._match = {}
        self._reiniciar_temporizadores()

    def tick(self):
        """Avanza un tick. El lider emite latidos; los demas se postulan al vencer su timeout."""
        if self.estado == "lider":
            self._desde_latido += 1
            if self._desde_latido >= self.latido:
                self._desde_latido = 0
                return self._difundir()
            return []
        self._espera += 1
        if self._espera >= self._limite:
            return self._iniciar_eleccion()
        return []

    def proponer(self, comando):
        """Solo el lider acepta comandos: los agrega al log y devuelve su indice (None si no es lider).

        La replicacion ocurre en el siguiente latido; el comando se APLICA cuando se confirma.
        """
        if self.estado != "lider":
            return None
        self.log.append((self.term, comando))
        self._match[self.id] = len(self.log)
        self._avanzar_commit()
        return len(self.log)

    # ------------------------------------------------------------- elecciones
    def _iniciar_eleccion(self):
        self.term += 1
        self.estado = "candidato"
        self.voto = self.id
        self.lider = None
        self._votos = {self.id}
        self._reiniciar_temporizadores()
        if len(self._votos) >= self._mayoria():
            return self._ser_lider()
        ultimo_idx, ultimo_term = self._ultimo()
        return [(p, {"tipo": "PedirVoto", "term": self.term, "de": self.id,
                     "ultimo_idx": ultimo_idx, "ultimo_term": ultimo_term}) for p in self.pares]

    def _ser_lider(self):
        self.estado = "lider"
        self.lider = self.id
        self._siguiente = {p: len(self.log) + 1 for p in self.pares}
        self._match = {p: 0 for p in self.pares}
        self._match[self.id] = len(self.log)
        self._desde_latido = 0
        return self._difundir()

    # ----------------------------------------------------------- replicacion
    def _enviar_a(self, p):
        sig = self._siguiente[p]
        prev_idx = sig - 1
        prev_term = self.log[prev_idx - 1][0] if prev_idx > 0 else 0
        return (p, {"tipo": "AgregarEntradas", "term": self.term, "de": self.id,
                    "prev_idx": prev_idx, "prev_term": prev_term,
                    "entradas": list(self.log[prev_idx:]), "commit": self.commit_index})

    def _difundir(self):
        return [self._enviar_a(p) for p in self.pares]

    def _avanzar_commit(self):
        for n in range(len(self.log), self.commit_index, -1):
            if self.log[n - 1][0] != self.term:
                break          # solo se cuentan replicas de entradas del term ACTUAL (Figura 8)
            if sum(1 for m in self._match.values() if m >= n) >= self._mayoria():
                self.commit_index = n
                break
        self._aplicar()

    # --------------------------------------------------------------- mensajes
    def recibir(self, msg):
        """Procesa un mensaje y devuelve la lista de ``(destino, mensaje)`` a enviar."""
        if msg["term"] > self.term:
            self._bajar(msg["term"])
        tipo = msg["tipo"]
        if tipo == "PedirVoto":
            return self._on_pedir_voto(msg)
        if tipo == "VotoResp":
            return self._on_voto_resp(msg)
        if tipo == "AgregarEntradas":
            return self._on_agregar(msg)
        if tipo == "AgregarResp":
            return self._on_agregar_resp(msg)
        raise ValueError(f"mensaje desconocido: {tipo!r}")

    def _on_pedir_voto(self, m):
        concedido = False
        if m["term"] == self.term:
            al_dia = (m["ultimo_term"], m["ultimo_idx"]) >= (self._ultimo()[1], self._ultimo()[0])
            if al_dia and self.voto in (None, m["de"]):
                self.voto = m["de"]
                concedido = True
                self._espera = 0
        return [(m["de"], {"tipo": "VotoResp", "term": self.term, "de": self.id, "concedido": concedido})]

    def _on_voto_resp(self, m):
        if self.estado != "candidato" or m["term"] != self.term or not m["concedido"]:
            return []
        self._votos.add(m["de"])
        if len(self._votos) >= self._mayoria():
            return self._ser_lider()
        return []

    def _on_agregar(self, m):
        def resp(exito, match):
            return [(m["de"], {"tipo": "AgregarResp", "term": self.term, "de": self.id,
                               "exito": exito, "match_idx": match})]

        if m["term"] < self.term:
            return resp(False, 0)
        self.estado = "seguidor"          # un candidato del mismo term cede ante un lider legitimo
        self.lider = m["de"]
        self._espera = 0
        prev = m["prev_idx"]
        if prev > len(self.log):
            return resp(False, len(self.log))
        if prev > 0 and self.log[prev - 1][0] != m["prev_term"]:
            return resp(False, prev - 1)
        for j, entrada in enumerate(m["entradas"]):
            idx = prev + 1 + j
            if idx <= len(self.log):
                if self.log[idx - 1][0] != entrada[0]:
                    del self.log[idx - 1:]         # conflicto: se descarta ese sufijo
                    self.log.append(tuple(entrada))
            else:
                self.log.append(tuple(entrada))
        ultimo_nuevo = prev + len(m["entradas"])
        if m["commit"] > self.commit_index:
            self.commit_index = min(m["commit"], ultimo_nuevo)
            self._aplicar()
        return resp(True, ultimo_nuevo)

    def _on_agregar_resp(self, m):
        if self.estado != "lider" or m["term"] != self.term:
            return []
        p = m["de"]
        if m["exito"]:
            self._match[p] = max(self._match[p], m["match_idx"])
            self._siguiente[p] = self._match[p] + 1
            self._avanzar_commit()
            return []
        self._siguiente[p] = max(1, min(self._siguiente[p] - 1, m["match_idx"] + 1))
        return [self._enviar_a(p)]
```

**Complejidad**

| Operación | Tiempo | Notas |
|---|---|---|
| `tick` | O(1) (+ O(P) mensajes al emitir latidos o iniciar elección) | P = pares |
| `recibir(PedirVoto / VotoResp)` | O(1) | |
| `recibir(AgregarEntradas)` | O(e) | e = entradas del mensaje |
| `_avanzar_commit` | O(L · P) en esta versión | L = entradas sin confirmar; en producción se ordena `match` y se toma la mediana: O(P log P) |
| Mensajes por entrada confirmada | O(P) | un viaje de ida y vuelta al líder: 1 RTT en el caso normal |
| Disponibilidad | necesita ⌊N/2⌋ + 1 nodos vivos y conectados | |


---

## Lab 4 — Resiliencia: reintentos, circuit breaker y límites

**Ideas clave**
- **Los reintentos son un arma de doble filo:** si un servicio está al 100 % de carga y cada cliente reintenta 3 veces, le llega **4× el tráfico justo cuando peor está**. Por eso un reintento correcto lleva: tope de intentos, **backoff exponencial** (`base · factor^k`, con tope), **jitter** (aleatoriedad para desincronizar a la manada), solo para errores **transitorios** (`reintentable`) y, mejor aún, un **presupuesto** global.
- **Jitter completo vs. igual:** `completo` = uniforme en `[0, bruto]` (mejor dispersión, algunos reintentos casi inmediatos); `igual` = `bruto/2 + uniforme(0, bruto/2)` (garantiza una espera mínima). Ambos reciben el generador por parámetro, así los tests son reproducibles (`rnd` falso que devuelve 0,25 permite comprobar la fórmula exacta).
- **Presupuesto de reintentos:** se permite reintentar mientras `reintentos < mínimo + ratio · peticiones` (p. ej. 10 % del tráfico). En una caída total el presupuesto se agota enseguida y el cliente deja de amplificar el problema; el test de la «tormenta» lo demuestra (12 llamadas totales en vez de 50).
- **Circuit breaker:** tres estados. *Cerrado*: cuenta fallos **consecutivos** (un éxito reinicia). *Abierto*: rechaza de inmediato (falla rápido en vez de acumular hilos esperando un timeout) y da respiro al servicio. *Semiabierto*: pasado el tiempo de espera, deja pasar **una sola** llamada de prueba a la vez; si funciona (las veces pedidas) cierra, si falla reabre y **reinicia la espera**. El estado se evalúa de forma perezosa con el reloj inyectado: nadie necesita un hilo temporizador.
- **Detalles que rompen implementaciones ingenuas:** (1) la «prueba única» necesita un indicador `probando` protegido por el lock, y debe liberarse también si la llamada lanza una excepción *ajena* al breaker; (2) solo se cuentan las excepciones configuradas (un `KeyError` por un bug no debe abrir el circuito); (3) la excepción original se re-lanza intacta; (4) con 8 hilos y 160 llamadas el contador de rechazos sale exacto (la sección crítica es correcta).
- **Ventana fija vs. deslizante:** la fija permite **2× el límite** en el borde de dos ventanas (el test dispara 10 peticiones en 0,1 s). El *log* deslizante es exacto pero guarda O(límite) marcas por clave; el *contador* deslizante estima con `previa · (1 − fracción) + actual` y usa O(1): error bajo con tráfico real (el test lo compara contra el log). Las peticiones **rechazadas no se registran**; si lo hicieran, un cliente que insiste nunca recuperaría su cupo.
- **Bulkhead (mamparo):** limita las ejecuciones simultáneas por dependencia **y falla rápido** (sin cola). Si el servicio de reportes se cuelga, solo agota *su* compartimento y el resto de la aplicación sigue con sus hilos. `finally` garantiza la liberación aunque la función lance.
- **Plazos (deadlines) frente a timeouts:** un timeout por llamada no limita la cadena completa (3 llamadas de 5 s = 15 s). Un **plazo** es un presupuesto de tiempo compartido: cada eslabón gasta del mismo y `hijo(max)` nunca lo extiende. Así una petición que ya no tiene sentido (el cliente se rindió) se cancela en toda la cadena.
- **Detector de fallos:** un nodo vivo es el que dio latidos hace menos de `timeout`. El límite es estricto (`>=` sospechoso) y en la práctica se usa un detector adaptativo (*phi accrual*) porque el «timeout correcto» depende de la red.
- **AIMD:** *aumento aditivo, disminución multiplicativa* (+1 por ventana de éxitos, ×½ ante un fallo) es lo que usa TCP y los limitadores adaptativos de concurrencia: converge hacia la capacidad real **sin conocerla** y reparte de forma justa entre competidores.

### Archivo: `lab04_resiliencia.py`
```python
"""Lab 4 - Resiliencia: reintentos, circuit breaker, limitadores, bulkhead y plazos.

Todo recibe el reloj, ``dormir`` y el generador aleatorio por parametro: los tests avanzan
un reloj falso en lugar de esperar, y los resultados son reproducibles.
"""
import math
import random
import threading
import time


# ----------------------------------------------------------- reintentos + backoff
def backoff(intento, base=0.1, factor=2.0, tope=30.0, jitter="ninguno", rnd=None):
    """Espera (segundos) antes del reintento numero ``intento`` (0 = primer reintento).

    ``bruto = min(tope, base * factor**intento)``. Jitter:
      * ``"ninguno"``  -> ``bruto``
      * ``"completo"`` -> uniforme en [0, bruto]            (``rnd.random() * bruto``)
      * ``"igual"``    -> ``bruto/2 + rnd.random() * bruto/2``
    El jitter evita que miles de clientes reintenten en el mismo instante (manada).
    """
    if intento < 0:
        raise ValueError("intento debe ser >= 0")
    if jitter not in ("ninguno", "completo", "igual"):
        raise ValueError(f"jitter desconocido: {jitter!r}")
    try:
        bruto = min(tope, base * factor ** intento)
    except OverflowError:
        bruto = tope
    if jitter == "ninguno":
        return bruto
    azar = (rnd or random).random()
    if jitter == "completo":
        return azar * bruto
    return bruto / 2 + azar * bruto / 2


class ReintentosAgotados(Exception):
    """Se agotaron los intentos. ``intentos`` = cuantos se hicieron; ``ultimo`` = ultima excepcion."""

    def __init__(self, intentos, ultimo):
        super().__init__(f"fallo tras {intentos} intento(s): {ultimo!r}")
        self.intentos = intentos
        self.ultimo = ultimo


class PresupuestoReintentos:
    """Limita los reintentos a una fraccion del trafico para evitar 'tormentas de reintentos'.

    Se permite reintentar mientras ``reintentos < minimo + ratio * peticiones``.
    """

    def __init__(self, ratio=0.1, minimo=10):
        if ratio < 0 or minimo < 0:
            raise ValueError("ratio y minimo deben ser >= 0")
        self.ratio = ratio
        self.minimo = minimo
        self.peticiones = 0
        self.reintentos = 0
        self._lock = threading.Lock()

    def registrar_peticion(self):
        with self._lock:
            self.peticiones += 1

    def puede_reintentar(self):
        """True (y consume una unidad) si queda presupuesto."""
        with self._lock:
            if self.reintentos < self.minimo + self.ratio * self.peticiones:
                self.reintentos += 1
                return True
            return False


def reintentar(fn, intentos=3, base=0.1, factor=2.0, tope=30.0, jitter="completo",
               reintentable=(Exception,), dormir=time.sleep, rnd=None, presupuesto=None):
    """Llama ``fn()`` hasta ``intentos`` veces EN TOTAL (>= 1) y devuelve su resultado.

    * Solo se reintentan las excepciones de ``reintentable``; cualquier otra se propaga al instante.
    * Entre intentos llama ``dormir(backoff(k, ...))`` con k = 0, 1, 2... (no duerme tras el ultimo).
    * Si se pasa ``presupuesto``, registra la peticion y consulta ``puede_reintentar()`` antes de
      cada reintento; sin presupuesto, se detiene de inmediato.
    * Al agotarse: ``ReintentosAgotados(intentos_hechos, ultima_excepcion)`` encadenada (``from``).
    """
    if intentos < 1:
        raise ValueError("intentos debe ser >= 1")
    if presupuesto is not None:
        presupuesto.registrar_peticion()
    hechos = 0
    while True:
        hechos += 1
        try:
            return fn()
        except reintentable as e:
            if hechos >= intentos or (presupuesto is not None and not presupuesto.puede_reintentar()):
                raise ReintentosAgotados(hechos, e) from e
            dormir(backoff(hechos - 1, base, factor, tope, jitter, rnd))


# ----------------------------------------------------------------- circuit breaker
class CircuitoAbierto(Exception):
    """El circuito esta abierto: la llamada ni siquiera se intento."""


class CircuitBreaker:
    """Cortacircuitos con tres estados.

    * ``cerrado``: todo pasa; ``umbral`` fallos CONSECUTIVOS lo abren (un exito reinicia la cuenta).
    * ``abierto``: rechaza con ``CircuitoAbierto`` hasta que pasan ``espera`` segundos.
    * ``semiabierto``: deja pasar UNA llamada de prueba a la vez (las demas se rechazan).
      ``exitos_para_cerrar`` exitos seguidos lo cierran; cualquier fallo lo reabre y reinicia la espera.
    Solo cuentan como fallo las excepciones de ``excepciones``; las demas se propagan sin afectarlo.
    ``estado`` es perezoso: pasa a ``semiabierto`` al consultarlo cuando ya vencio la espera.
    """

    def __init__(self, umbral=5, espera=30.0, exitos_para_cerrar=2, excepciones=(Exception,),
                 reloj=time.monotonic):
        if umbral < 1 or exitos_para_cerrar < 1 or espera < 0:
            raise ValueError("parametros invalidos")
        self.umbral = umbral
        self.espera = espera
        self.exitos_para_cerrar = exitos_para_cerrar
        self.excepciones = excepciones
        self.reloj = reloj
        self.rechazadas = 0
        self._lock = threading.Lock()
        self._estado = "cerrado"
        self._fallos = 0
        self._exitos = 0
        self._abierto_en = 0.0
        self._probando = False

    def _actualizar(self):
        if self._estado == "abierto" and self.reloj() - self._abierto_en >= self.espera:
            self._estado = "semiabierto"
            self._exitos = 0
            self._probando = False

    @property
    def estado(self):
        with self._lock:
            self._actualizar()
            return self._estado

    def _abrir(self):
        self._estado = "abierto"
        self._abierto_en = self.reloj()
        self._fallos = 0
        self._exitos = 0
        self._probando = False

    def llamar(self, fn, *args, **kwargs):
        with self._lock:
            self._actualizar()
            if self._estado == "abierto" or (self._estado == "semiabierto" and self._probando):
                self.rechazadas += 1
                raise CircuitoAbierto("circuito abierto")
            if self._estado == "semiabierto":
                self._probando = True
        try:
            resultado = fn(*args, **kwargs)
        except self.excepciones:
            with self._lock:
                if self._estado == "semiabierto":
                    self._abrir()
                else:
                    self._fallos += 1
                    if self._fallos >= self.umbral:
                        self._abrir()
            raise
        except BaseException:
            with self._lock:
                self._probando = False       # no cuenta como fallo, pero libera la prueba en curso
            raise
        with self._lock:
            if self._estado == "semiabierto":
                self._probando = False
                self._exitos += 1
                if self._exitos >= self.exitos_para_cerrar:
                    self._estado = "cerrado"
                    self._fallos = 0
            else:
                self._fallos = 0
        return resultado


# --------------------------------------------------------------- limitadores de tasa
class VentanaFija:
    """Contador por ventanas alineadas al reloj. Defecto: hasta 2x el limite en el borde."""

    def __init__(self, limite, ventana, reloj=time.monotonic):
        self.limite, self.ventana, self.reloj = limite, ventana, reloj
        self._cubos = {}      # clave -> (indice_ventana, cuenta)

    def permitir(self, clave="global"):
        idx = math.floor(self.reloj() / self.ventana)
        i, n = self._cubos.get(clave, (idx, 0))
        if i != idx:
            n = 0
        if n >= self.limite:
            self._cubos[clave] = (idx, n)
            return False
        self._cubos[clave] = (idx, n + 1)
        return True


class VentanaDeslizanteLog:
    """Exacta: guarda las marcas de tiempo aceptadas dentro de ``(ahora - ventana, ahora]``.

    Memoria O(limite) por clave. Una peticion se acepta si hay menos de ``limite`` marcas vigentes.
    Las rechazadas NO se registran.
    """

    def __init__(self, limite, ventana, reloj=time.monotonic):
        self.limite, self.ventana, self.reloj = limite, ventana, reloj
        self._marcas = {}

    def permitir(self, clave="global"):
        ahora = self.reloj()
        marcas = self._marcas.setdefault(clave, [])
        corte = ahora - self.ventana
        while marcas and marcas[0] <= corte:
            marcas.pop(0)
        if len(marcas) >= self.limite:
            return False
        marcas.append(ahora)
        return True


class VentanaDeslizanteContador:
    """Aproximada, O(1) de memoria: pondera la ventana anterior por cuanto se solapa.

    ``estimado = previa * (1 - fraccion_transcurrida) + actual``. Se acepta si ``estimado + 1 <= limite``.
    Si pasaron 2 o mas ventanas sin trafico, la previa vale 0.
    """

    def __init__(self, limite, ventana, reloj=time.monotonic):
        self.limite, self.ventana, self.reloj = limite, ventana, reloj
        self._estado = {}     # clave -> [indice, previa, actual]

    def permitir(self, clave="global"):
        ahora = self.reloj()
        idx = math.floor(ahora / self.ventana)
        e = self._estado.setdefault(clave, [idx, 0, 0])
        if idx != e[0]:
            e[1] = e[2] if idx == e[0] + 1 else 0
            e[2] = 0
            e[0] = idx
        fraccion = (ahora - idx * self.ventana) / self.ventana
        if e[1] * (1 - fraccion) + e[2] + 1 > self.limite:
            return False
        e[2] += 1
        return True


# --------------------------------------------------------------- aislamiento y plazos
class BulkheadLleno(Exception):
    """No hay cupo en el compartimento."""


class Bulkhead:
    """Mamparo: como maximo ``maximo`` ejecuciones simultaneas; el resto falla RAPIDO (no hace cola)."""

    def __init__(self, maximo):
        if maximo < 1:
            raise ValueError("maximo debe ser >= 1")
        self.maximo = maximo
        self._en_uso = 0
        self._lock = threading.Lock()

    @property
    def en_uso(self):
        with self._lock:
            return self._en_uso

    def ejecutar(self, fn, *args, **kwargs):
        with self._lock:
            if self._en_uso >= self.maximo:
                raise BulkheadLleno(f"{self._en_uso}/{self.maximo} en uso")
            self._en_uso += 1
        try:
            return fn(*args, **kwargs)
        finally:
            with self._lock:
                self._en_uso -= 1


class PlazoVencido(Exception):
    """El plazo (deadline) de la operacion ya vencio."""


class Plazo:
    """Deadline propagable: cada eslabon de una cadena de llamadas gasta del MISMO presupuesto."""

    def __init__(self, segundos, reloj=time.monotonic):
        if segundos < 0:
            raise ValueError("segundos debe ser >= 0")
        self.reloj = reloj
        self._fin = reloj() + segundos

    def restante(self):
        return max(0.0, self._fin - self.reloj())

    @property
    def expirado(self):
        return self.reloj() >= self._fin

    def verificar(self):
        if self.expirado:
            raise PlazoVencido("plazo agotado")

    def hijo(self, maximo):
        """Sub-plazo: ``min(restante, maximo)``. Nunca extiende el del padre."""
        return Plazo(min(self.restante(), maximo), self.reloj)


# ------------------------------------------------------ deteccion de fallos y carga
class DetectorFallos:
    """Detector por latidos: un nodo esta vivo si su ultimo latido fue hace menos de ``timeout``."""

    def __init__(self, timeout, reloj=time.monotonic):
        self.timeout, self.reloj = timeout, reloj
        self._ultimo = {}

    def latido(self, nodo):
        self._ultimo[nodo] = self.reloj()

    def olvidar(self, nodo):
        self._ultimo.pop(nodo, None)

    def vivos(self):
        ahora = self.reloj()
        return sorted(n for n, t in self._ultimo.items() if ahora - t < self.timeout)

    def sospechosos(self):
        ahora = self.reloj()
        return sorted(n for n, t in self._ultimo.items() if ahora - t >= self.timeout)


class AIMD:
    """Control de concurrencia 'aumento aditivo, disminucion multiplicativa' (como TCP).

    ``exito()``: x += 1/x (aprox. +1 por ventana completa); ``fallo()``: x *= decremento.
    ``limite`` = ``int(x)``; x siempre queda en [minimo, maximo].
    """

    def __init__(self, inicial=10, minimo=1, maximo=1000, decremento=0.5):
        if not (minimo <= inicial <= maximo) or minimo < 1 or not 0 < decremento < 1:
            raise ValueError("parametros invalidos")
        self.minimo, self.maximo, self.decremento = minimo, maximo, decremento
        self._x = float(inicial)

    @property
    def limite(self):
        return int(self._x)

    def exito(self):
        self._x = min(self.maximo, self._x + 1.0 / self._x)

    def fallo(self):
        self._x = max(self.minimo, self._x * self.decremento)
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `backoff` / `reintentar` | O(1) por intento | O(1) | el tiempo real lo domina `dormir` |
| `CircuitBreaker.llamar` | O(1) | O(1) | un lock corto, **no** retenido durante `fn` |
| `VentanaFija.permitir` | O(1) | O(claves) | |
| `VentanaDeslizanteLog.permitir` | O(k) amortizado | O(límite · claves) | `pop(0)` es O(n); una `deque` lo haría O(1) |
| `VentanaDeslizanteContador.permitir` | O(1) | O(claves) | aproximado |
| `Bulkhead.ejecutar` | O(1) | O(1) | |
| `AIMD.exito` / `fallo` | O(1) | O(1) | |


---

## Lab 5 — Mensajería y eventos

**Ideas clave**
- **Entrega «al menos una vez»:** el consumidor recibe, procesa y luego confirma (`ack`). Si muere entre procesar y confirmar, el mensaje reaparece (*visibility timeout*) y se procesa **otra vez**. Elegir «como máximo una vez» (confirmar antes de procesar) pierde mensajes si el consumidor muere. **«Exactamente una vez» no existe en la red**: se logra con entrega repetida + operaciones **idempotentes**.
- **Cola con visibilidad:** `recibir` oculta el mensaje un tiempo y cada entrega crea un **recibo nuevo**; un recibo viejo ya no puede confirmar (si no, un consumidor lento borraría un mensaje que otro está procesando). `extender` alarga la invisibilidad para trabajos largos, pero no si ya venció. `rechazar` (NACK) lo devuelve ya.
- **DLQ (cola de mensajes muertos):** un mensaje que falla `max_entregas` veces es un «mensaje veneno»; si siguiera circulando bloquearía la cola o la saturaría de reintentos. Se aparta y se inspecciona a mano. El test comprueba que los mensajes sanos siguen fluyendo mientras el veneno se aísla.
- **Deduplicación en el productor:** `dedup_id` hace idempotente el *envío* (el productor reintenta si no recibió confirmación). La idempotencia del *consumo* es otra, independiente.
- **Log particionado (Kafka):** una cola se vacía al leerla; un **log** se conserva y cada lector lleva su **offset**. La partición se elige por `hash(clave) % n` (hash estable) → mismo cliente = misma partición = **orden preservado por clave**; no hay orden global entre particiones. Más particiones = más paralelismo pero menos garantías de orden.
- **Grupos de consumidores:** cada partición la lee **un solo miembro** del grupo (si no, se perdería el orden); con más miembros que particiones, sobran. Al cambiar la membresía hay **rebalanceo**: la posición vuelve al último offset *confirmado*, así que lo que se leyó pero no se confirmó se **reprocesa**. Confirmar *después* de procesar = al menos una vez; *antes* = como máximo una (ambos tests).
- **Retraso (lag):** `fin − confirmado` por partición es la métrica operativa más importante de un sistema de eventos: un lag creciente significa que los consumidores no dan abasto.
- **Consumidor idempotente:** registrar el id **después** de procesar con éxito (si falla, el reintento debe poder ejecutarse) y serializar las entregas simultáneas del mismo id con un lock por id. El test de integración con una cola que pierde el 40 % de los ack termina con el saldo exacto.
- **Reordenador:** TCP en miniatura. Entrega en orden números de secuencia que llegan desordenados y duplicados: guarda los futuros, descarta los ya entregados, libera la racha contigua.
- **Outbox:** el problema de la doble escritura («guardar en la BD **y** publicar el evento» no es atómico: si el proceso muere entre ambos, o hay estado sin evento o evento sin estado). Solución: el evento se guarda en la **misma transacción** que el cambio, y un despachador aparte publica los pendientes en orden; marca el evento como publicado solo **después** de publicar y se detiene en el primer fallo para no reordenar. Costo: puede publicar dos veces (muerte tras publicar, antes de marcar) → el consumidor debe ser idempotente.
- **Saga:** sin transacciones distribuidas (2PC no escala ni tolera particiones), cada paso tiene su **compensación**; si uno falla se compensan los completados en **orden inverso**. El paso que falló no se compensa (se asume atómico); si una compensación falla se anota y se sigue con las demás (hay que alertar a un humano). Las compensaciones deben ser idempotentes porque pueden reintentarse.
- **Event sourcing:** el estado es un *plegado* de los eventos; `agregar(stream, versión_esperada, evento)` implementa **concurrencia optimista**: si otro escritor se adelantó, `ConflictoVersion` y el cliente relee y reintenta. El test con 6 escritores deja 300 eventos y el orden por escritor intacto.

### Archivo: `lab05_mensajeria.py`
```python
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

Entrega = collections.namedtuple("Entrega", "id cuerpo intentos recibo")
ResultadoSaga = collections.namedtuple("ResultadoSaga", "ok completados compensados error fallos_compensacion")


# ------------------------------------------------------------- cola con ack y DLQ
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
        if visibilidad <= 0 or max_entregas < 1:
            raise ValueError("visibilidad > 0 y max_entregas >= 1")
        self.visibilidad = visibilidad
        self.max_entregas = max_entregas
        self.reloj = reloj
        self._msgs = {}                 # id -> dict (en orden de insercion = orden de envio)
        self._dedup = {}
        self._recibos = {}
        self._muertos = []
        self._n = 0
        self._r = 0
        self._lock = threading.RLock()

    def enviar(self, cuerpo, dedup_id=None):
        with self._lock:
            if dedup_id is not None and dedup_id in self._dedup:
                return self._dedup[dedup_id]
            self._n += 1
            mid = f"m{self._n}"
            self._msgs[mid] = {"id": mid, "cuerpo": cuerpo, "intentos": 0, "visible_en": float("-inf"), "recibo": None}
            if dedup_id is not None:
                self._dedup[dedup_id] = mid
            return mid

    def _purgar(self):
        ahora = self.reloj()
        for mid in [m for m, d in self._msgs.items() if d["visible_en"] <= ahora and d["intentos"] >= self.max_entregas]:
            d = self._msgs.pop(mid)
            self._recibos.pop(d["recibo"], None)
            self._muertos.append((d["id"], d["cuerpo"], d["intentos"]))

    def recibir(self, max_n=1):
        with self._lock:
            self._purgar()
            ahora = self.reloj()
            salida = []
            for d in self._msgs.values():
                if len(salida) >= max_n:
                    break
                if d["visible_en"] <= ahora:
                    d["intentos"] += 1
                    d["visible_en"] = ahora + self.visibilidad
                    self._recibos.pop(d["recibo"], None)
                    self._r += 1
                    d["recibo"] = f"r{self._r}"
                    self._recibos[d["recibo"]] = d["id"]
                    salida.append(Entrega(d["id"], d["cuerpo"], d["intentos"], d["recibo"]))
            return salida

    def _por_recibo(self, recibo):
        mid = self._recibos.get(recibo)
        d = self._msgs.get(mid)
        return d if d is not None and d["recibo"] == recibo else None

    def confirmar(self, recibo):
        with self._lock:
            d = self._por_recibo(recibo)
            if d is None:
                return False
            del self._msgs[d["id"]]
            del self._recibos[recibo]
            return True

    def rechazar(self, recibo):
        """NACK: el mensaje vuelve a estar visible ya (cuenta como entrega hecha)."""
        with self._lock:
            d = self._por_recibo(recibo)
            if d is None:
                return False
            d["visible_en"] = self.reloj()
            return True

    def extender(self, recibo, segundos):
        """Alarga la invisibilidad (``ahora + segundos``) si el recibo sigue vigente y no ha vencido."""
        with self._lock:
            d = self._por_recibo(recibo)
            if d is None or d["visible_en"] <= self.reloj():
                return False
            d["visible_en"] = self.reloj() + segundos
            return True

    def pendientes(self):
        """Mensajes aun vivos (visibles + invisibles), sin contar los muertos."""
        with self._lock:
            self._purgar()
            return len(self._msgs)

    def visibles(self):
        with self._lock:
            self._purgar()
            ahora = self.reloj()
            return sum(1 for d in self._msgs.values() if d["visible_en"] <= ahora)

    def muertos(self):
        """Lista de ``(id, cuerpo, intentos)`` de la DLQ."""
        with self._lock:
            self._purgar()
            return list(self._muertos)


# ---------------------------------------------------------- log particionado (Kafka)
class LogParticionado:
    """Tema con ``n`` particiones; cada una es un log de solo-agregar con offsets 0, 1, 2...

    La particion de un mensaje con clave es ``int(sha256(str(clave))[:8]) % n``: todos los mensajes
    con la misma clave van a la misma particion y conservan su orden. Sin clave: round robin.
    """

    def __init__(self, n):
        if n < 1:
            raise ValueError("n debe ser >= 1")
        self.n = n
        self._logs = [[] for _ in range(n)]
        self._rr = 0
        self._lock = threading.Lock()

    def particion_de(self, clave):
        return int.from_bytes(hashlib.sha256(str(clave).encode("utf-8")).digest()[:8], "big") % self.n

    def producir(self, clave, valor):
        """Agrega y devuelve ``(particion, offset)``."""
        with self._lock:
            if clave is None:
                p = self._rr % self.n
                self._rr += 1
            else:
                p = self.particion_de(clave)
            self._logs[p].append((clave, valor))
            return p, len(self._logs[p]) - 1

    def leer(self, particion, offset, max_n=100):
        """Hasta ``max_n`` registros ``(offset, clave, valor)`` desde ``offset`` (inclusive)."""
        if offset < 0:
            raise ValueError("offset negativo")
        with self._lock:
            parte = self._logs[particion][offset: offset + max_n]
        return [(offset + i, c, v) for i, (c, v) in enumerate(parte)]

    def fin(self, particion):
        """Offset del PROXIMO registro (= cantidad de registros de la particion)."""
        with self._lock:
            return len(self._logs[particion])


class GrupoConsumidores:
    """Grupo con reparto de particiones y offsets confirmados (commit).

    Reparto: miembros ordenados; el miembro i recibe las particiones ``p`` con ``p % len(miembros) == i``.
    ``sondear`` lee desde la POSICION del grupo (que avanza al leer); ``commit`` fija el offset
    confirmado de las particiones del miembro. Cuando cambia la membresia (rebalanceo) la posicion
    vuelve al ultimo offset confirmado: lo leido pero no confirmado se REPROCESA (al-menos-una-vez).
    """

    def __init__(self, log, nombre="grupo"):
        self.log = log
        self.nombre = nombre
        self._miembros = []
        self._confirmado = {p: 0 for p in range(log.n)}
        self._pos = dict(self._confirmado)

    @property
    def miembros(self):
        return list(self._miembros)

    def unirse(self, miembro):
        if miembro not in self._miembros:
            self._miembros.append(miembro)
            self._miembros.sort()
            self._pos = dict(self._confirmado)

    def salir(self, miembro):
        if miembro in self._miembros:
            self._miembros.remove(miembro)
            self._pos = dict(self._confirmado)

    def asignacion(self, miembro):
        if miembro not in self._miembros:
            return []
        i = self._miembros.index(miembro)
        return [p for p in range(self.log.n) if p % len(self._miembros) == i]

    def sondear(self, miembro, max_n=100):
        """Registros ``(particion, offset, clave, valor)`` de las particiones del miembro, por particion."""
        salida = []
        for p in self.asignacion(miembro):
            if len(salida) >= max_n:
                break
            for off, c, v in self.log.leer(p, self._pos[p], max_n - len(salida)):
                salida.append((p, off, c, v))
                self._pos[p] = off + 1
        return salida

    def commit(self, miembro):
        for p in self.asignacion(miembro):
            self._confirmado[p] = self._pos[p]

    def confirmado(self, particion):
        return self._confirmado[particion]

    def retraso(self):
        """'Lag': registros del tema aun no confirmados por el grupo."""
        return sum(self.log.fin(p) - self._confirmado[p] for p in range(self.log.n))


# ------------------------------------------------------------- idempotencia / orden
class ConsumidorIdempotente:
    """Ejecuta ``procesar(payload)`` UNA sola vez por ``id`` aunque el mensaje llegue repetido.

    El id se registra DESPUES de procesar con exito: si ``procesar`` falla, la excepcion se propaga
    y un reintento volvera a procesarlo. Devuelve ``"procesado"`` o ``"duplicado"``.
    Entregas simultaneas del mismo id se serializan (el segundo ve el duplicado).
    """

    def __init__(self, procesar):
        self.procesar = procesar
        self._vistos = set()
        self._locks = {}
        self._guard = threading.Lock()

    def manejar(self, id, payload):
        with self._guard:
            lock = self._locks.setdefault(id, threading.Lock())
        with lock:
            if id in self._vistos:
                return "duplicado"
            self.procesar(payload)
            self._vistos.add(id)
            return "procesado"

    def vistos(self):
        return len(self._vistos)


class ReordenadorSecuencia:
    """Entrega en orden y sin duplicados mensajes numerados 1, 2, 3... que llegan desordenados."""

    def __init__(self):
        self._siguiente = 1
        self._espera = {}

    @property
    def siguiente(self):
        return self._siguiente

    def pendientes(self):
        return len(self._espera)

    def recibir(self, seq, valor):
        """Devuelve la lista (posiblemente vacia) de valores que ya se pueden entregar en orden."""
        if seq < self._siguiente or seq in self._espera:
            return []
        self._espera[seq] = valor
        listos = []
        while self._siguiente in self._espera:
            listos.append(self._espera.pop(self._siguiente))
            self._siguiente += 1
        return listos


# ------------------------------------------------------------------------ outbox
class Outbox:
    """Patron 'transactional outbox': el cambio de negocio y el evento se guardan en UNA transaccion.

    Un despachador aparte publica los eventos pendientes en orden. Si publicar falla, el evento
    sigue pendiente (se reintenta despues), asi que la entrega es al-menos-una-vez y NUNCA se pierde
    un evento aunque el proceso muera entre guardar y publicar (el problema de la 'doble escritura').
    """

    def __init__(self, conn):
        self.conn = conn
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS outbox ("
                         "id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL, "
                         "payload TEXT NOT NULL, publicado INTEGER NOT NULL DEFAULT 0)")

    def ejecutar(self, negocio, tipo, payload):
        """``negocio(conn)`` y el INSERT del evento van en la misma transaccion (todo o nada)."""
        with self.conn:
            negocio(self.conn)
            self.conn.execute("INSERT INTO outbox (tipo, payload) VALUES (?, ?)",
                              (tipo, json.dumps(payload, sort_keys=True)))

    def pendientes(self):
        return self.conn.execute("SELECT COUNT(*) FROM outbox WHERE publicado = 0").fetchone()[0]

    def despachar(self, publicar, lote=100):
        """Publica hasta ``lote`` eventos en orden de id: ``publicar(id, tipo, payload)``.

        Marca cada uno como publicado SOLO despues de que ``publicar`` termine bien. Al primer fallo
        se detiene (para no reordenar) y propaga la excepcion. Devuelve cuantos publico.
        """
        filas = self.conn.execute("SELECT id, tipo, payload FROM outbox WHERE publicado = 0 "
                                  "ORDER BY id LIMIT ?", (lote,)).fetchall()
        hechos = 0
        for eid, tipo, payload in filas:
            publicar(eid, tipo, json.loads(payload))
            with self.conn:
                self.conn.execute("UPDATE outbox SET publicado = 1 WHERE id = ?", (eid,))
            hechos += 1
        return hechos


# ------------------------------------------------------------------------- saga
class Saga:
    """Orquestador de transaccion distribuida con compensaciones.

    ``pasos``: lista de ``(nombre, accion, compensacion)``; ambas reciben el ``contexto`` (dict).
    Si una accion falla, se ejecutan las compensaciones de los pasos YA completados, en orden inverso
    (el paso que fallo no se compensa: se asume atomico). Si una compensacion falla se anota y se
    continua con las demas. Devuelve ``ResultadoSaga(ok, completados, compensados, error, fallos_compensacion)``
    con los nombres; ``error`` es la excepcion que abortó (None si ok).
    """

    def __init__(self, pasos):
        nombres = [p[0] for p in pasos]
        if len(set(nombres)) != len(nombres):
            raise ValueError("nombres de paso repetidos")
        self.pasos = list(pasos)

    def ejecutar(self, contexto=None):
        contexto = {} if contexto is None else contexto
        completados = []
        for nombre, accion, _ in self.pasos:
            try:
                accion(contexto)
            except Exception as e:
                compensados, fallos = [], []
                comp = {n: c for n, _, c in self.pasos}
                for hecho in reversed(completados):
                    try:
                        comp[hecho](contexto)
                        compensados.append(hecho)
                    except Exception as e2:
                        fallos.append((hecho, e2))
                return ResultadoSaga(False, completados, compensados, e, fallos)
            completados.append(nombre)
        return ResultadoSaga(True, completados, [], None, [])


# ---------------------------------------------------------------- event sourcing
class ConflictoVersion(Exception):
    """La version esperada del stream no coincide con la real (otro escritor se adelanto)."""


class AlmacenEventos:
    """Almacen de eventos de solo-agregar con concurrencia optimista por stream."""

    def __init__(self):
        self._streams = {}
        self._lock = threading.Lock()

    def version(self, stream):
        return len(self._streams.get(stream, ()))

    def agregar(self, stream, version_esperada, evento):
        """Agrega ``evento`` si el stream tiene exactamente ``version_esperada`` eventos.

        Devuelve la nueva version. ``ConflictoVersion`` si no coincide.
        """
        with self._lock:
            actual = len(self._streams.get(stream, ()))
            if actual != version_esperada:
                raise ConflictoVersion(f"{stream}: esperada {version_esperada}, actual {actual}")
            self._streams.setdefault(stream, []).append(evento)
            return actual + 1

    def leer(self, stream, desde=0):
        return list(self._streams.get(stream, ()))[desde:]

    def reconstruir(self, stream, reductor, inicial):
        """Estado = plegado (fold) de los eventos: ``estado = reductor(estado, evento)``."""
        estado = inicial
        for e in self.leer(stream):
            estado = reductor(estado, e)
        return estado
```

**Complejidad**

| Elemento | Tiempo | Notas |
|---|---|---|
| `ColaMensajes.recibir` | O(M) por llamada en esta versión | un índice por tiempo de visibilidad (heap) lo haría O(log M) |
| `ColaMensajes.confirmar` | O(1) | por el índice de recibos |
| `LogParticionado.producir` | O(1) | |
| `LogParticionado.leer` | O(max_n) | |
| `GrupoConsumidores.sondear` | O(max_n) | |
| `ConsumidorIdempotente.manejar` | O(1) | `_vistos` crece: en producción se guarda con TTL (24–72 h) |
| `ReordenadorSecuencia.recibir` | O(1) amortizado | |
| `Outbox.despachar` | O(lote) | con índice parcial sobre `publicado = 0` |
| `Saga.ejecutar` | O(pasos) | |
| `AlmacenEventos.agregar` | O(1) | `reconstruir` es O(eventos): por eso existen los *snapshots* |


---

## Lab 6 — IaC, CI/CD, SLOs, métricas y orquestación

**Ideas clave**
- **Terraform en 40 líneas:** infraestructura como código = (1) un **grafo de dependencias** y (2) una **diferencia** entre el estado deseado y el real. `planificar` calcula qué crear, actualizar, **reemplazar** (cambia un campo inmutable: hay que destruir y recrear) y borrar; `aplicar` produce el estado nuevo. Propiedad clave: **idempotencia/convergencia**: tras aplicar, un nuevo plan está vacío (el test lo comprueba con 100 estados aleatorios). La **deriva** (alguien cambió algo a mano) aparece como una actualización en el siguiente plan.
- **Orden:** se crea lo que otros necesitan **primero** y se borra en el orden **inverso** (no puedes borrar la red mientras la máquina que la usa sigue viva). El orden topológico usa el algoritmo de Kahn con desempate alfabético para ser **determinista** (un plan que cambia de orden entre ejecuciones no se puede revisar). Un ciclo es un error de diseño: `CicloError` devuelve el ciclo concreto (`a -> b -> a`), no solo «hay un ciclo».
- **`niveles_paralelos`:** el nivel de un nodo es 1 + el mayor nivel de sus dependencias; los nodos de un mismo nivel pueden ejecutarse a la vez. La longitud de la lista es el **camino crítico** del pipeline: el tiempo mínimo de CI no baja de ahí por muchos runners que agregues.
- **Pipeline CI:** un fallo omite a los **dependientes** (`omitido`) pero no a los independientes: en CI quieres ver *todo* lo que falla, no solo lo primero. La **caché por clave** (hash del contenido de las entradas) evita repetir trabajo: si la clave coincide, el trabajo no corre (`cache`) y cuenta como éxito; si cambia, se recalcula. Un fallo **nunca** se guarda en caché. Un resultado «falso» (`0`) sigue siendo un acierto de caché: se compara con `in`, no con la veracidad del valor.
- **Matriz de compilación:** producto cartesiano de ejes (SO × versión), con `excluir` (combinación parcial) e `incluir` (casos extra). Los tamaños multiplican (3×4×5 = 60 trabajos): una matriz sin control es la forma más rápida de gastar los minutos de CI.
- **SLI → SLO → SLA:** el *indicador* mide (fracción de peticiones buenas), el *objetivo* fija la meta interna (99,9 %) y el *acuerdo* es el compromiso contractual (con penalización), siempre más laxo que el SLO. El **presupuesto de error** es `1 − SLO`: 99,9 % en 30 días son **43,2 minutos** de fallo permitidos. Mientras queda presupuesto se lanza rápido; si se agota, se prioriza la fiabilidad.
- **Tasa de quema (burn rate):** `(malos/total) / (1 − SLO)`. 1,0 = gastas el presupuesto exactamente al ritmo de la ventana; 14,4 sostenido durante 1 h consume el 2 % del presupuesto mensual (umbral clásico de página). La alerta **multiventana** exige que se supere en la ventana larga (evita falsas alarmas por picos) **y** en la corta (evita seguir avisando cuando ya se resolvió). Con `float` evita comparar exactamente en el umbral: `0.0144 / 0.001` da `14.399999999999999`.
- **Composición:** componentes en serie multiplican sus disponibilidades (tres de 99,9 % → 99,7 %: **la cadena es más débil que su eslabón más débil**); réplicas independientes en paralelo multiplican sus *indisponibilidades* (dos de 99 % → 99,99 %). La independencia es el supuesto frágil: dos réplicas en la misma zona caen juntas.
- **Capacidad (Ley de Little):** concurrencia = tasa × latencia (1 000 rps × 0,2 s = 200 peticiones simultáneas). Se divide entre la capacidad útil por servidor (sin pasar del ~70 % de utilización: cerca del 100 % las colas explotan) y se suma redundancia (N+1).
- **Métricas estilo Prometheus:** *contador* (solo sube; los reinicios se detectan al derivar), *gauge* (sube y baja) e *histograma* (cubetas **acumulativas** `le` + suma + cuenta). El formato de exposición es texto plano: `# HELP`, `# TYPE`, `nombre{etiqueta="valor"} número`; las etiquetas se ordenan y los valores se **escapan** (`\`, `"`, salto de línea). `parsear_exposicion` es su inverso y los tests comprueban la ida y vuelta.
- **Cuantiles desde histogramas:** el histograma no guarda valores, solo cuentas por cubeta; el cuantil se **estima** por interpolación lineal dentro de la cubeta (`histogram_quantile`). La precisión depende de cuántas cubetas tengas alrededor del valor que te importa (p. ej. tu SLO de latencia debe ser un límite de cubeta). Nunca promedies percentiles de distintas instancias: se agregan las **cubetas**.
- **`tasa` y reinicios:** `rate()` = incremento / tiempo; si el contador **baja**, el proceso se reinició y el nuevo valor cuenta entero (130 = 100 + 30 en el test).
- **Actualización gradual (rolling update):** `maxSurge` (pods extra permitidos) y `maxUnavailable` (cuántos pueden faltar). El bucle es: promover los que ya arrancaron → eliminar viejos mientras se mantenga el mínimo disponible → crear nuevos hasta el máximo. Un pod nuevo no cuenta como disponible hasta pasar su `readiness` (un paso); por eso con `surge = 0` y `no_disponibles = 0` el despliegue **no puede avanzar** y se rechaza. Los tests recorren 12×5×4 combinaciones verificando que nunca se rompen ni el mínimo ni el máximo.
- **Autoescalado (HPA):** `réplicas = ⌈actuales × métrica / objetivo⌉` con una **tolerancia** del 10 % para no oscilar y límites mín/máx. Escalar hacia arriba debe ser inmediato; hacia abajo, con **estabilización**: se baja solo hasta la **mayor** recomendación de los últimos 5 minutos, así unos picos breves no provocan «aserrado» (el test con picos cada minuto nunca baja).

### Archivo: `lab06_plataforma.py`
```python
"""Lab 6 - Plataforma: IaC, CI/CD, SLOs, metricas y orquestacion.

El nucleo de las herramientas de DevOps es mucho mas pequeno de lo que parece:
Terraform = grafo de dependencias + diff entre estado deseado y real; un CI = DAG de trabajos
con cache; Prometheus = contadores/histogramas + un formato de texto; Kubernetes = bucles de
reconciliacion. Aqui construyes la logica de cada uno con funciones puras y deterministas.
"""
import collections
import copy
import heapq
import itertools
import math
import re
import threading
import time

Plan = collections.namedtuple("Plan", "crear actualizar reemplazar borrar")
ResultadoPipeline = collections.namedtuple("ResultadoPipeline", "estados resultados orden errores")


# ------------------------------------------------------------ grafo de dependencias
class CicloError(ValueError):
    """Hay un ciclo de dependencias. ``ciclo`` es una lista cerrada: ['a', 'b', 'a']."""

    def __init__(self, ciclo):
        super().__init__("ciclo de dependencias: " + " -> ".join(map(str, ciclo)))
        self.ciclo = ciclo


def _validar_grafo(grafo):
    for nodo, deps in grafo.items():
        for d in deps:
            if d not in grafo:
                raise ValueError(f"{nodo!r} depende de {d!r}, que no existe")


def orden_topologico(grafo):
    """Orden en que se pueden construir los nodos. ``grafo[n]`` = lista de dependencias de ``n``.

    Algoritmo de Kahn con desempate alfabetico (resultado determinista). ``ValueError`` si una
    dependencia no existe; ``CicloError`` (con el ciclo) si hay un ciclo.
    """
    _validar_grafo(grafo)
    pendientes = {n: set(deps) for n, deps in grafo.items()}
    dependientes = collections.defaultdict(list)
    for n, deps in pendientes.items():
        for d in deps:
            dependientes[d].append(n)
    listos = [n for n, deps in pendientes.items() if not deps]
    heapq.heapify(listos)
    orden = []
    while listos:
        n = heapq.heappop(listos)
        orden.append(n)
        for m in dependientes[n]:
            pendientes[m].discard(n)
            if not pendientes[m]:
                heapq.heappush(listos, m)
    if len(orden) != len(grafo):
        resto = {n for n in grafo if n not in set(orden)}
        actual = min(resto)
        camino = [actual]
        while True:
            siguiente = min(d for d in grafo[actual] if d in resto)
            if siguiente in camino:
                raise CicloError(camino[camino.index(siguiente):] + [siguiente])
            camino.append(siguiente)
            actual = siguiente
    return orden


def niveles_paralelos(grafo):
    """Agrupa los nodos en etapas: los de una misma etapa no dependen entre si y pueden correr en paralelo.

    Nivel de un nodo = 1 + el mayor nivel de sus dependencias (0 si no tiene). Cada etapa va ordenada.
    """
    orden = orden_topologico(grafo)
    nivel = {}
    for n in orden:
        nivel[n] = 1 + max((nivel[d] for d in grafo[n]), default=-1)
    etapas = collections.defaultdict(list)
    for n, k in nivel.items():
        etapas[k].append(n)
    return [sorted(etapas[k]) for k in sorted(etapas)]


# ------------------------------------------------------------ IaC: plan y aplicar
def planificar(deseado, actual, deps=None, inmutables=()):
    """Diff entre el estado ``deseado`` y el ``actual`` (ambos dict nombre -> configuracion).

    Devuelve ``Plan(crear, actualizar, reemplazar, borrar)``:
      * crear: en deseado y no en actual; * borrar: en actual y no en deseado;
      * actualizar: en ambos con configuracion distinta (cambio 'in-place');
      * reemplazar: en ambos y difiere alguna clave de ``inmutables`` (hay que borrar y recrear).
    Orden: crear/actualizar/reemplazar en orden de dependencias (primero lo que otros necesitan);
    borrar en el orden INVERSO (primero los dependientes). ``deps``: nombre -> lista de nombres.
    ``ValueError`` si un recurso deseado depende de uno que no esta en ``deseado``.
    """
    deps = deps or {}
    for n in deseado:
        for d in deps.get(n, []):
            if d not in deseado:
                raise ValueError(f"{n!r} depende de {d!r}, que no esta en el estado deseado")
    todos = set(deseado) | set(actual)
    orden = orden_topologico({n: [d for d in deps.get(n, []) if d in todos] for n in todos})
    crear, actualizar, reemplazar, borrar = [], [], [], []
    for n in orden:
        if n in deseado and n not in actual:
            crear.append(n)
        elif n in actual and n not in deseado:
            borrar.append(n)
        elif deseado[n] != actual[n]:
            if any(deseado[n].get(k) != actual[n].get(k) for k in inmutables):
                reemplazar.append(n)
            else:
                actualizar.append(n)
    borrar.reverse()
    return Plan(crear, actualizar, reemplazar, borrar)


def aplicar(plan, deseado, actual):
    """Estado resultante de aplicar ``plan`` (copia profunda: no modifica ``actual`` ni ``deseado``)."""
    nuevo = copy.deepcopy(actual)
    for n in plan.borrar:
        del nuevo[n]
    for n in itertools.chain(plan.reemplazar, plan.crear, plan.actualizar):
        nuevo[n] = copy.deepcopy(deseado[n])
    return nuevo


# ------------------------------------------------------------------- CI / CD
def ejecutar_pipeline(trabajos, cache=None):
    """Ejecuta un DAG de trabajos en orden topologico.

    ``trabajos[nombre] = {"necesita": [...], "accion": fn(entradas) -> resultado, "clave_cache": str|None}``.
    ``entradas`` es ``{dependencia: resultado}``. Estados: ``ok``, ``fallido`` (la accion lanzo una
    excepcion), ``omitido`` (alguna dependencia fallo u fue omitida) y ``cache`` (``clave_cache``
    ya estaba en ``cache``: no se ejecuta; cuenta como exito para los dependientes).
    Un fallo NO detiene los trabajos independientes. Si hay ``cache``, los resultados ``ok`` se guardan.
    """
    orden = orden_topologico({n: list(t.get("necesita", [])) for n, t in trabajos.items()})
    estados, resultados, errores = {}, {}, {}
    for n in orden:
        t = trabajos[n]
        necesita = list(t.get("necesita", []))
        if any(estados[d] in ("fallido", "omitido") for d in necesita):
            estados[n] = "omitido"
            continue
        clave = t.get("clave_cache")
        if cache is not None and clave is not None and clave in cache:
            estados[n] = "cache"
            resultados[n] = cache[clave]
            continue
        try:
            resultados[n] = t["accion"]({d: resultados[d] for d in necesita})
        except Exception as e:
            estados[n] = "fallido"
            errores[n] = e
            continue
        estados[n] = "ok"
        if cache is not None and clave is not None:
            cache[clave] = resultados[n]
    return ResultadoPipeline(estados, resultados, orden, errores)


def expandir_matriz(ejes, excluir=(), incluir=()):
    """Matriz de construccion (como ``strategy.matrix``): producto cartesiano de ``ejes``.

    Mantiene el orden de los ejes y de sus valores. ``excluir``: lista de dicts parciales; se quita
    toda combinacion que los contenga. ``incluir``: combinaciones extra que se anexan al final.
    """
    nombres = list(ejes)
    combos = [dict(zip(nombres, valores)) for valores in itertools.product(*(ejes[n] for n in nombres))]
    combos = [c for c in combos if not any(all(c.get(k) == v for k, v in ex.items()) for ex in excluir)]
    return combos + [dict(i) for i in incluir]


# ------------------------------------------------------------------ SLI / SLO / SLA
def _validar_slo(slo):
    if not 0 < slo < 1:
        raise ValueError("el SLO debe estar en (0, 1), p. ej. 0.999")


def minutos_permitidos(slo, dias=30):
    """Minutos de indisponibilidad que tolera un SLO en ``dias`` dias: (1 - slo) * dias * 1440."""
    _validar_slo(slo)
    return (1 - slo) * dias * 1440


def disponibilidad(buenos, total):
    """Fraccion de eventos buenos; sin trafico (total == 0) se considera 1.0."""
    if total < 0 or buenos < 0 or buenos > total:
        raise ValueError("0 <= buenos <= total")
    return 1.0 if total == 0 else buenos / total


def consumo_presupuesto(slo, buenos, total):
    """Fraccion del presupuesto de error consumida: (1 - disponibilidad) / (1 - slo). > 1 = SLO incumplido."""
    _validar_slo(slo)
    return (1 - disponibilidad(buenos, total)) / (1 - slo)


def tasa_quema(slo, malos, total):
    """'Burn rate': velocidad de consumo. 1.0 = gastas el presupuesto justo al ritmo de la ventana."""
    _validar_slo(slo)
    if total == 0:
        return 0.0
    return (malos / total) / (1 - slo)


def debe_alertar(slo, larga, corta, umbral):
    """Alerta multiventana: avisa solo si la tasa de quema supera ``umbral`` en AMBAS ventanas.

    ``larga`` y ``corta`` son ``(malos, total)``. La larga evita alertar por picos breves; la corta
    evita seguir alertando cuando el problema ya se resolvio.
    """
    return tasa_quema(slo, *larga) >= umbral and tasa_quema(slo, *corta) >= umbral


def dias_hasta_agotar(tasa, consumido=0.0, dias=30):
    """Dias que faltan para agotar el presupuesto a una ``tasa`` de quema constante.

    ``consumido`` es la fraccion ya gastada (0..1). ``inf`` si ``tasa <= 0``; 0 si ya se agoto.
    """
    if tasa <= 0:
        return math.inf
    return max(0.0, (1 - consumido) * dias / tasa)


def disponibilidad_serie(*componentes):
    """Si TODOS deben funcionar: el producto. Tres 99.9 % en serie dan ~99.7 %."""
    return math.prod(componentes)


def disponibilidad_paralelo(*componentes):
    """Si basta CON UNO (redundancia independiente): 1 - producto de las indisponibilidades."""
    return 1 - math.prod(1 - c for c in componentes)


def servidores_necesarios(rps, latencia_s, concurrencia_por_servidor, utilizacion_max=0.7, redundancia=0):
    """Capacidad por la Ley de Little: concurrencia = rps * latencia.

    ``ceil(concurrencia / (concurrencia_por_servidor * utilizacion_max)) + redundancia`` (N+1 => 1).
    """
    if min(rps, latencia_s, concurrencia_por_servidor) <= 0 or not 0 < utilizacion_max <= 1 or redundancia < 0:
        raise ValueError("parametros invalidos")
    return math.ceil(rps * latencia_s / (concurrencia_por_servidor * utilizacion_max)) + redundancia


# ----------------------------------------------------------------- metricas
_NOMBRE = re.compile(r"^[a-zA-Z_:][a-zA-Z0-9_:]*$")
_ETIQUETA = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
_LINEA = re.compile(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+(\S+)$")
_PAR = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:[^"\\]|\\.)*)"')


_UNO = r'[a-zA-Z_][a-zA-Z0-9_]*="(?:[^"\\]|\\.)*"'
_PARES = re.compile("^" + _UNO + "(?:," + _UNO + ")*$")


def _clave(etiquetas):
    for k in etiquetas:
        if not _ETIQUETA.match(k):
            raise ValueError(f"nombre de etiqueta invalido: {k!r}")
    return tuple(sorted((k, str(v)) for k, v in etiquetas.items()))


def _num(v):
    if v == math.inf:
        return "+Inf"
    if float(v) == int(v):
        return str(int(v))
    return repr(float(v))


def _esc(valor):
    return valor.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _fmt(nombre, pares):
    if not pares:
        return nombre
    return nombre + "{" + ",".join(f'{k}="{_esc(v)}"' for k, v in pares) + "}"


class Contador:
    """Solo sube (los reinicios se detectan al calcular tasas)."""

    tipo = "counter"

    def __init__(self, nombre, ayuda=""):
        self.nombre, self.ayuda = nombre, ayuda
        self._v = {}
        self._lock = threading.Lock()

    def inc(self, n=1, **etiquetas):
        if n < 0:
            raise ValueError("un contador no puede decrecer")
        k = _clave(etiquetas)
        with self._lock:
            self._v[k] = self._v.get(k, 0) + n

    def valor(self, **etiquetas):
        return self._v.get(_clave(etiquetas), 0)

    def _lineas(self):
        return [f"{_fmt(self.nombre, k)} {_num(v)}" for k, v in sorted(self._v.items())]


class Gauge:
    """Valor que sube y baja (memoria, tamano de cola)."""

    tipo = "gauge"

    def __init__(self, nombre, ayuda=""):
        self.nombre, self.ayuda = nombre, ayuda
        self._v = {}
        self._lock = threading.Lock()

    def set(self, v, **etiquetas):
        k = _clave(etiquetas)
        with self._lock:
            self._v[k] = v

    def inc(self, n=1, **etiquetas):
        k = _clave(etiquetas)
        with self._lock:
            self._v[k] = self._v.get(k, 0) + n

    def dec(self, n=1, **etiquetas):
        self.inc(-n, **etiquetas)

    def valor(self, **etiquetas):
        return self._v.get(_clave(etiquetas), 0)

    def _lineas(self):
        return [f"{_fmt(self.nombre, k)} {_num(v)}" for k, v in sorted(self._v.items())]


class Histograma:
    """Distribucion en cubetas acumulativas (``le`` = 'menor o igual'), mas suma y cuenta."""

    tipo = "histogram"

    def __init__(self, nombre, buckets, ayuda=""):
        b = sorted(buckets)
        if not b or len(set(b)) != len(b) or b[0] <= 0 or math.inf in b:
            raise ValueError("buckets: positivos, distintos y finitos (el +Inf es implicito)")
        self.nombre, self.ayuda, self.buckets = nombre, ayuda, b
        self._datos = {}     # clave -> [cuentas por bucket (no acumuladas, con +Inf al final), suma]
        self._lock = threading.Lock()

    def observar(self, v, **etiquetas):
        k = _clave(etiquetas)
        with self._lock:
            d = self._datos.setdefault(k, [[0] * (len(self.buckets) + 1), 0.0])
            for i, limite in enumerate(self.buckets):
                if v <= limite:
                    d[0][i] += 1
                    break
            else:
                d[0][-1] += 1
            d[1] += v

    def cuenta(self, **etiquetas):
        d = self._datos.get(_clave(etiquetas))
        return sum(d[0]) if d else 0

    def suma(self, **etiquetas):
        d = self._datos.get(_clave(etiquetas))
        return d[1] if d else 0.0

    def cuantil(self, q, **etiquetas):
        """Estimacion del cuantil ``q`` (0..1) por interpolacion lineal dentro de la cubeta (como ``histogram_quantile``).

        ``None`` si no hay observaciones. Si cae en la cubeta +Inf devuelve el mayor limite finito.
        """
        if not 0 <= q <= 1:
            raise ValueError("q en [0, 1]")
        d = self._datos.get(_clave(etiquetas))
        if not d or sum(d[0]) == 0:
            return None
        total = sum(d[0])
        rango = q * total
        acumulado = 0
        for i, limite in enumerate(self.buckets):
            previo = acumulado
            acumulado += d[0][i]
            if acumulado >= rango and d[0][i] > 0:
                inferior = self.buckets[i - 1] if i > 0 else 0.0
                return inferior + (limite - inferior) * (rango - previo) / d[0][i]
        return self.buckets[-1]

    def _lineas(self):
        salida = []
        for k, (cuentas, suma) in sorted(self._datos.items()):
            acum = 0
            for limite, c in zip(self.buckets + [math.inf], cuentas):
                acum += c
                salida.append(f"{_fmt(self.nombre + '_bucket', k + (('le', _num(limite)),))} {acum}")
            salida.append(f"{_fmt(self.nombre + '_sum', k)} {_num(suma)}")
            salida.append(f"{_fmt(self.nombre + '_count', k)} {acum}")
        return salida


class Registro:
    """Coleccion de metricas con exportacion en el formato de texto de Prometheus."""

    def __init__(self):
        self._metricas = {}

    def _obtener(self, cls, nombre, *args):
        if not _NOMBRE.match(nombre):
            raise ValueError(f"nombre de metrica invalido: {nombre!r}")
        m = self._metricas.get(nombre)
        if m is None:
            m = self._metricas[nombre] = cls(nombre, *args)
        elif not isinstance(m, cls):
            raise ValueError(f"{nombre!r} ya existe como {m.tipo}")
        return m

    def contador(self, nombre, ayuda=""):
        return self._obtener(Contador, nombre, ayuda)

    def gauge(self, nombre, ayuda=""):
        return self._obtener(Gauge, nombre, ayuda)

    def histograma(self, nombre, buckets, ayuda=""):
        return self._obtener(Histograma, nombre, buckets, ayuda)

    def exponer(self):
        """Texto: ``# HELP``, ``# TYPE`` y una linea por serie; metricas ordenadas por nombre."""
        lineas = []
        for nombre in sorted(self._metricas):
            m = self._metricas[nombre]
            if m.ayuda:
                lineas.append(f"# HELP {nombre} " + m.ayuda.replace("\\", "\\\\").replace("\n", "\\n"))
            lineas.append(f"# TYPE {nombre} {m.tipo}")
            lineas.extend(m._lineas())
        return "\n".join(lineas) + "\n"


def parsear_exposicion(texto):
    """Inverso de ``exponer``: ``{(nombre, ((etiqueta, valor), ...)): float}`` (etiquetas ordenadas).

    Ignora comentarios y lineas vacias. ``ValueError`` ante una linea mal formada.
    """
    muestras = {}
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        m = _LINEA.match(linea)
        if not m:
            raise ValueError(f"linea invalida: {linea!r}")
        nombre, etiquetas, valor = m.groups()
        pares = []
        if etiquetas:
            if not _PARES.match(etiquetas):
                raise ValueError(f"etiquetas invalidas en {linea!r}")
            for k, v in _PAR.findall(etiquetas):
                pares.append((k, v.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")))
        try:
            numero = math.inf if valor == "+Inf" else float(valor)
        except ValueError:
            raise ValueError(f"valor invalido en {linea!r}") from None
        muestras[(nombre, tuple(sorted(pares)))] = numero
    return muestras


def tasa(muestras):
    """Incremento por segundo de un contador, tolerando reinicios (como ``rate()``).

    ``muestras``: lista de ``(t, valor)``. Cuando el valor BAJA se asume un reinicio a 0: el nuevo
    valor cuenta entero como incremento. 0.0 si hay menos de 2 muestras o ``dt == 0``.
    """
    if len(muestras) < 2:
        return 0.0
    muestras = sorted(muestras)
    dt = muestras[-1][0] - muestras[0][0]
    if dt <= 0:
        return 0.0
    incremento = 0.0
    for (_, a), (_, b) in zip(muestras, muestras[1:]):
        incremento += b - a if b >= a else b
    return incremento / dt


# --------------------------------------------------------- orquestacion (K8s)
def rolling_update(viejos, deseado, surge=1, no_disponibles=0):
    """Simula una actualizacion gradual. Estado = ``(viejos, listos, arrancando)``; devuelve todos los estados.

    Cada paso (en este orden):
      1. los que estaban ``arrancando`` pasan a ``listos``;
      2. se eliminan viejos mientras ``viejos + listos >= deseado - no_disponibles``;
      3. se crean nuevos mientras ``total <= deseado + surge`` y no se pase de ``deseado``.
    Termina en ``(0, deseado, 0)``. ``ValueError`` si ``surge == 0 and no_disponibles == 0``
    (no puede avanzar) o si algun parametro es negativo. El primer elemento es ``(viejos, 0, 0)``.
    """
    if viejos < 0 or deseado < 0 or surge < 0 or no_disponibles < 0:
        raise ValueError("parametros negativos")
    if surge == 0 and no_disponibles == 0:
        raise ValueError("surge y no_disponibles no pueden ser ambos 0: la actualizacion se atasca")
    v, listos, arrancando = viejos, 0, 0
    estados = [(v, listos, arrancando)]
    minimo = max(0, deseado - no_disponibles)
    for _ in range(10 * (viejos + deseado) + 10):
        if (v, listos, arrancando) == (0, deseado, 0):
            return estados
        listos, arrancando = listos + arrancando, 0
        v -= min(v, max(0, v + listos - minimo))
        crear = max(0, min(deseado - listos, deseado + surge - (v + listos)))
        arrancando = crear
        estados.append((v, listos, arrancando))
    raise RuntimeError("la actualizacion no converge")


def replicas_deseadas(actuales, metrica, objetivo, minimo=1, maximo=100, tolerancia=0.1):
    """Formula del HPA: ``ceil(actuales * metrica / objetivo)``, acotada a ``[minimo, maximo]``.

    Si la razon esta dentro de ``tolerancia`` de 1.0 no se cambia nada (evita oscilar). Con 0
    replicas actuales devuelve ``minimo``.
    """
    if objetivo <= 0 or minimo < 0 or maximo < minimo:
        raise ValueError("parametros invalidos")
    if actuales == 0:
        return minimo
    razon = metrica / objetivo
    n = actuales if abs(razon - 1) <= tolerancia else math.ceil(actuales * razon)
    return max(minimo, min(maximo, n))


class Autoescalador:
    """HPA con estabilizacion: sube de inmediato pero baja solo hasta la MAYOR recomendacion reciente.

    Guarda las recomendaciones de los ultimos ``ventana_bajada`` segundos (las de ``t < ahora - ventana``
    se descartan). Si la recomendacion actual >= ``actuales`` se devuelve tal cual; si es menor se
    devuelve ``min(actuales, max(recomendaciones en la ventana))``.
    """

    def __init__(self, objetivo, minimo=1, maximo=100, tolerancia=0.1, ventana_bajada=300.0, reloj=time.monotonic):
        self.objetivo, self.minimo, self.maximo = objetivo, minimo, maximo
        self.tolerancia, self.ventana, self.reloj = tolerancia, ventana_bajada, reloj
        self._historial = []

    def decidir(self, actuales, metrica):
        rec = replicas_deseadas(actuales, metrica, self.objetivo, self.minimo, self.maximo, self.tolerancia)
        ahora = self.reloj()
        self._historial.append((ahora, rec))
        self._historial = [(t, r) for t, r in self._historial if t >= ahora - self.ventana]
        if rec >= actuales:
            return rec
        return min(actuales, max(r for _, r in self._historial))
```

**Complejidad**

| Función | Tiempo | Notas |
|---|---|---|
| `orden_topologico` | O((V + E) log V) | el `log V` es el heap del desempate |
| `niveles_paralelos` | O(V + E) tras el orden | |
| `planificar` | O((V + E) log V + V·C) | C = tamaño de una configuración al compararla |
| `ejecutar_pipeline` | O(V + E) + lo que cueste cada trabajo | |
| `expandir_matriz` | O(∏ valores por eje) | |
| `Registro.exponer` | O(series log series) | |
| `Histograma.observar` | O(b) | b = cubetas (con `bisect`, O(log b)) |
| `Histograma.cuantil` | O(b) | |
| `parsear_exposicion` | O(tamaño del texto) | |
| `rolling_update` | O(viejos + deseado) pasos | |
| `Autoescalador.decidir` | O(ventana) en esta versión | |
