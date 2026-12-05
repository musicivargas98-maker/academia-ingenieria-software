# Módulo 1 — Datos distribuidos y consenso

| | |
|---|---|
| **Duración** | Semanas 1–5 (≈ 5 semanas a 20–25 h) |
| **Temas del campus (`index.html`)** | *Datos distribuidos: CAP, consistencia, replicación y sharding* · *Consenso: Raft y Paxos* |
| **Laboratorios** | [Lab 1 — Particionado](../../ejercicios/fase_05/lab01_particionado.py) (anillo, rendezvous, Bloom) · [Lab 2 — Tiempo, CRDTs y quórums](../../ejercicios/fase_05/lab02_consistencia.py) · [Lab 3 — Raft](../../ejercicios/fase_05/lab03_raft.py) |
| **Lecturas** | *Designing Data-Intensive Applications* (Kleppmann) caps. 5, 6, 8, 9 · MIT 6.824 (lecturas y vídeos de Raft) · *In Search of an Understandable Consensus Algorithm* (Ongaro y Ousterhout, 2014) · *Time, Clocks and the Ordering of Events* (Lamport, 1978) · *Dynamo* (DeCandia et al., 2007) |
| **Prerrequisito** | Fases 3 y 4: concurrencia, redes (TCP/HTTP), transacciones y réplicas desde la óptica de una sola base de datos |

> **Mapa mental del módulo.** Un sistema distribuido es un conjunto de computadoras que **fallan de forma independiente** y se comunican por una red que **pierde, duplica, retrasa y reordena** mensajes. Casi todo el módulo es la respuesta a una pregunta: *¿cómo logro que varias máquinas, que no se pueden poner de acuerdo sobre qué hora es, se pongan de acuerdo sobre un dato?*

## Mapa de laboratorios

| Concepto del módulo | Dónde se practica | Qué comprobarás |
|---|---|---|
| Hash consistente, nodos virtuales, réplicas | Lab 1 · `AnilloHash` | Agregar un nodo mueve ~1/(N+1) de las claves, todas hacia el nuevo |
| Hash de encuentro, filtros de Bloom | Lab 1 · `rendezvous`, `FiltroBloom` | Sin falsos negativos; tasa de falsos positivos acotada |
| Relojes de Lamport y vectores de versiones | Lab 2 · `RelojLamport`, `vv_*` | Orden parcial (antisimetría, transitividad) y hermanos concurrentes |
| CRDTs (G/PN-Counter, OR-Set, LWW) | Lab 2 | Convergencia con fusiones en orden aleatorio |
| Quórums R + W > N, reparación en lectura | Lab 2 · `AlmacenQuorum` | Lectura fresca con cualquier patrón de caídas |
| Elección de líder, replicación del log, seguridad | Lab 3 · `NodoRaft` | 4 invariantes verificadas en cada tick de simulaciones con caos |

---

## 1. Qué cambia cuando hay más de una máquina

### 1.1 Las ocho falacias (Deutsch/Gosling)
La red es fiable · la latencia es cero · el ancho de banda es infinito · la red es segura · la topología no cambia · hay un solo administrador · el costo de transporte es cero · la red es homogénea. Cada falacia es una categoría de bug en producción.

### 1.2 Fallo parcial: el cambio conceptual
En un programa de un solo proceso, una llamada **funciona o lanza una excepción**. En una red hay un tercer resultado: **no sabes**. Si el cliente hizo `retirar(30)` y recibió *timeout*, puede ser que (a) la solicitud nunca llegó, (b) llegó y se ejecutó, pero la respuesta se perdió, o (c) el servidor sigue procesándola. Desde fuera los tres son idénticos.

```python
import random

class Servidor:
    def __init__(self):
        self.saldo = 100
        self.aplicados = set()

    def retirar(self, monto, id_op=None):
        if id_op is not None and id_op in self.aplicados:
            return "ok (repetido)"
        self.saldo -= monto
        if id_op is not None:
            self.aplicados.add(id_op)
        return "ok"

def llamar(servidor, monto, rnd, id_op=None, p=0.3):
    if rnd.random() < p:
        raise TimeoutError("la solicitud se perdió")
    resultado = servidor.retirar(monto, id_op)
    if rnd.random() < p:
        raise TimeoutError("la respuesta se perdió")      # ¡pero el retiro YA ocurrió!
    return resultado

def cliente_insistente(con_id, semilla):
    rnd, srv = random.Random(semilla), Servidor()
    for _ in range(50):
        try:
            llamar(srv, 30, rnd, id_op="op-1" if con_id else None)
            break
        except TimeoutError:
            continue                                    # reintentar es lo único que puede hacer
    return srv.saldo

sin_id = [cliente_insistente(False, s) for s in range(200)]
con_id = [cliente_insistente(True, s) for s in range(200)]
print("sin id  :", sorted(set(sin_id)))
print("con id  :", sorted(set(con_id)))
assert set(con_id) == {70}                       # idempotencia: un solo retiro, siempre
assert any(s < 70 for s in sin_id)               # sin ella, algunos clientes cobran de más
assert 70 in sin_id
```

**Lección:** reintentar es obligatorio (si no, pierdes operaciones) y **peligroso** (si no, las duplicas). La salida es la **idempotencia**: darle a cada operación un identificador para que repetirla tenga el mismo efecto que hacerla una vez. Aparecerá en cada módulo de esta fase.

### 1.3 Modelos de fallo
| Modelo | Qué puede pasar | Ejemplo | Quién lo tolera |
|---|---|---|---|
| **Fallo-parada (crash-stop)** | El nodo se detiene y no vuelve | Servidor que se apaga | Réplicas + quórum |
| **Crash-recovery** | Se detiene y vuelve, conservando el disco | Reinicio de un proceso | **Raft** (`term`, `voto` y `log` persistentes; `reiniciar()` del Lab 3) |
| **Omisión** | Pierde mensajes (envío o recepción) | Búfer lleno, paquetes caídos | Reintentos + idempotencia |
| **Partición de red** | El grupo se divide en islas que no se ven | Cable cortado, *switch* defectuoso | Quórums de mayoría |
| **Bizantino** | Miente o se comporta de forma arbitraria | Bug de corrupción, atacante | PBFT, blockchains (fuera de alcance) |

Y dos modelos de **tiempo**: **síncrono** (hay cotas conocidas de latencia: casi nunca se cumple) y **asíncrono** (sin cotas: no puedes distinguir un nodo caído de uno lento). Los sistemas reales son *parcialmente síncronos*: se comportan bien casi siempre y los algoritmos usan **timeouts** como mejor suposición.

## 2. Tiempo, orden y causalidad

### 2.1 Por qué no sirve el reloj de pared
Cada máquina tiene su reloj, con deriva (decenas de ppm) y saltos (NTP corrige hacia atrás). Dos eventos en máquinas distintas con marcas `10:00:00.005` y `10:00:00.003` **no** se pueden ordenar con seguridad. Usar `time.time()` para decidir «quién escribió último» pierde datos (lo verás en el Lab 2: LWW).

### 2.2 Relojes lógicos
**Lamport.** Cada proceso lleva un contador: suma 1 en cada evento; al enviar manda su valor; al recibir toma `max(local, recibido) + 1`. Garantiza **si a → b entonces T(a) < T(b)**, pero no el inverso. Sirve para tener un orden total consistente con la causalidad (útil, por ejemplo, para desempatar).

**Vectores de versiones.** Un contador por nodo. `a` ocurrió antes que `b` si todos los componentes de `a` son ≤ que los de `b` (y alguno <). Si ninguno domina, los eventos son **concurrentes**: ni uno causó al otro. Es exactamente la información que necesita un sistema para saber que hay un **conflicto**.

```python
def comparar(a, b):
    claves = set(a) | set(b)
    menor = any(a.get(k, 0) < b.get(k, 0) for k in claves)
    mayor = any(a.get(k, 0) > b.get(k, 0) for k in claves)
    if menor and mayor:
        return "concurrente"
    return "antes" if menor else "después" if mayor else "igual"

def incrementar(v, nodo):
    n = dict(v); n[nodo] = n.get(nodo, 0) + 1
    return n

def fusionar(a, b):
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in set(a) | set(b)}

# A escribe el carrito; B y C lo modifican SIN verse entre sí
v0 = incrementar({}, "A")                    # {A:1}
vb = incrementar(v0, "B")                    # B añade «leche»
vc = incrementar(v0, "C")                    # C añade «pan»
assert comparar(v0, vb) == "antes" and comparar(v0, vc) == "antes"
assert comparar(vb, vc) == "concurrente"     # conflicto: hay que reconciliar
# quien reconcilia fusiona los vectores e incrementa: la nueva versión domina a ambas
resuelta = incrementar(fusionar(vb, vc), "A")
assert comparar(vb, resuelta) == "antes" and comparar(vc, resuelta) == "antes"
print(v0, vb, vc, resuelta)
```
Amazon Dynamo usó esto para el carrito: ante versiones concurrentes devuelve **ambas** (*hermanos*) y la aplicación las une; el peor caso es que un artículo borrado reaparezca, jamás que se pierda uno añadido.

**Relojes con error acotado (TrueTime).** Google Spanner usa GPS y relojes atómicos y expone `now()` como un intervalo `[temprano, tarde]`; para ordenar transacciones **espera** a que la incertidumbre pase (~7 ms). Es el ejemplo de que, con hardware especial, se puede comprar consistencia con latencia.

## 3. Modelos de consistencia

De más fuerte a más débil (cada nivel es una **promesa** sobre qué puede ver un lector):

| Modelo | Promesa | Costo |
|---|---|---|
| **Linealizable** (consistencia fuerte) | Cada operación parece ocurrir en un instante entre su inicio y su fin; todos ven el mismo orden y lo más reciente | Coordinación en cada escritura: latencia, indisponible en partición |
| **Secuencial** | Hay un orden total común que respeta el orden de cada cliente (no necesariamente el tiempo real) | Algo más barata |
| **Causal** | Si b depende de a, todos ven a antes que b; lo concurrente puede verse en cualquier orden | Vectores/dependencias; **la más fuerte que sigue disponible** durante una partición |
| **Lectura de tus escrituras / monótona** | Un cliente nunca ve su dato «retroceder» | Sesiones pegajosas (*sticky*) o tokens de versión |
| **Eventual** | Si dejan de llegar escrituras, todas las réplicas **convergen** | Lo más barato; la aplicación debe tolerar lecturas viejas y conflictos |

### 3.1 CAP, bien entendido
El teorema (Gilbert y Lynch, 2002): ante una **partición de red** (P), un sistema debe elegir entre **consistencia linealizable** (C) y **disponibilidad** (A: todo nodo que responde, devuelve una respuesta). Tres errores comunes:
1. *«Elige 2 de 3»* es engañoso: **P no es opcional** (las redes se parten). La elección real es C o A **mientras dura la partición**.
2. Sin partición **no** tienes que renunciar a nada… salvo latencia. Eso es **PACELC**: si hay **P**artición, elige **A** o **C**; **E**lse (si no), elige **L**atencia o **C**onsistencia.
3. «C» de CAP es *linealizabilidad*, no «la C de ACID» (invariantes de integridad).

```python
class Replica:
    def __init__(self, nombre):
        self.nombre, self.valor, self.marca = nombre, None, (0, "")

class Cluster:
    """Dos réplicas de un registro. modo='CP' rechaza escrituras sin mayoría; 'AP' acepta siempre."""
    def __init__(self, modo):
        self.modo, self.a, self.b, self.particionado, self.reloj = modo, Replica("a"), Replica("b"), False, 0

    def escribir(self, en, valor):
        self.reloj += 1
        r = self.a if en == "a" else self.b
        if self.modo == "CP" and self.particionado:
            raise RuntimeError("sin quórum: escritura rechazada (consistente, no disponible)")
        r.valor, r.marca = valor, (self.reloj, en)
        if not self.particionado:
            otro = self.b if r is self.a else self.a
            otro.valor, otro.marca = valor, r.marca

    def sanar(self):
        self.particionado = False
        ganador = max(self.a, self.b, key=lambda r: r.marca)        # LWW
        for r in (self.a, self.b):
            r.valor, r.marca = ganador.valor, ganador.marca

# CP: durante la partición, la escritura falla (no hay divergencia)
cp = Cluster("CP"); cp.particionado = True
try:
    cp.escribir("a", "X")
    raise AssertionError("debió fallar")
except RuntimeError:
    pass
assert cp.a.valor is None and cp.b.valor is None

# AP: las dos islas aceptan escrituras y divergen; al sanar se pierde una (LWW)
ap = Cluster("AP"); ap.particionado = True
ap.escribir("a", "de-A"); ap.escribir("b", "de-B")
assert (ap.a.valor, ap.b.valor) == ("de-A", "de-B")          # lecturas distintas: inconsistencia
ap.sanar()
assert ap.a.valor == ap.b.valor == "de-B"                     # convergen... y «de-A» se perdió
print("AP convergió a", ap.a.valor)
```
**Cómo decidir:** un saldo bancario, un inventario con stock 1 o un lock → **CP** (mejor rechazar que mentir). Un carrito, un contador de «me gusta», una sesión de usuario → **AP** con resolución de conflictos (CRDTs, vectores, LWW si perder una escritura es aceptable).

## 4. Replicación

| Esquema | Cómo | Ventaja | Riesgo |
|---|---|---|---|
| **Líder-seguidor** (primario-réplica) | Un líder acepta escrituras y las propaga | Simple, sin conflictos, lecturas escalables en seguidores | **Retraso de replicación** (lecturas viejas), *failover* |
| **Multi-líder** | Varios líderes (p. ej. uno por región) | Escrituras locales, tolera la caída de una región | **Conflictos de escritura**: requieren vectores, CRDT o LWW |
| **Sin líder (Dynamo)** | Escribe en W de N réplicas, lee de R | Disponible ante caídas; sintonizable | Quórums, reparación en lectura, hermanos |

- **Sincrónica vs. asíncrona:** esperar a que la réplica confirme da durabilidad pero cada réplica lenta frena la escritura. Lo común es **semisíncrona** (1 réplica síncrona, el resto asíncronas): ante la caída del líder hay al menos una copia al día.
- **Retraso de replicación:** el usuario guarda su perfil (líder) y lo recarga (seguidor atrasado) y «no se guardó». Soluciones: *lectura de tus escrituras* (leer del líder tras escribir, o con un token de versión) y *lecturas monótonas*.
- **Failover y *split brain*:** cuando el líder «desaparece» y se promueve a otro, pero el viejo **sigue vivo** (solo estaba aislado o pausado por el recolector de basura), hay **dos líderes**. Es la causa de muchas pérdidas de datos reales. Defensas: elegir líder por **consenso** (Raft), usar **leases** con expiración y, sobre todo, **tokens de cerrojo (fencing)**:

```python
class ServicioDeLocks:
    """Cada concesión del lock trae un token MAYOR que el anterior."""
    def __init__(self):
        self.token = 0
    def adquirir(self):
        self.token += 1
        return self.token

class Almacen:
    def __init__(self, con_fencing):
        self.con_fencing, self.max_token, self.datos = con_fencing, 0, {}
    def escribir(self, token, clave, valor):
        if self.con_fencing and token < self.max_token:
            raise PermissionError(f"token {token} obsoleto (ya vi {self.max_token})")
        self.max_token = max(self.max_token, token)
        self.datos[clave] = valor

def escenario(con_fencing):
    locks, almacen = ServicioDeLocks(), Almacen(con_fencing)
    token_a = locks.adquirir()              # A obtiene el lock...
    #   ...A se pausa (GC de 30 s). Su lease expira.
    token_b = locks.adquirir()              # B obtiene el lock y escribe
    almacen.escribir(token_b, "archivo", "versión de B")
    try:                                    # A despierta convencido de que sigue teniendo el lock
        almacen.escribir(token_a, "archivo", "versión de A (obsoleta)")
    except PermissionError:
        pass
    return almacen.datos["archivo"]

assert escenario(con_fencing=False) == "versión de A (obsoleta)"     # corrupción silenciosa
assert escenario(con_fencing=True) == "versión de B"                 # el almacén protege el dato
print("el lock por sí solo NO basta: el recurso debe verificar el token")
```

## 5. Quórums, hermanos y CRDTs
En un sistema sin líder se escribe en **W** réplicas y se lee de **R** de las **N**. Si **R + W > N**, todo conjunto de lectura **se solapa** con todo conjunto de escritura (principio del palomar) y la lectura ve la última escritura confirmada, **sin importar qué nodos estén caídos**. Compruébalo por fuerza bruta:

```python
from itertools import combinations

def siempre_se_solapan(n, w, r):
    nodos = range(n)
    return all(set(ws) & set(rs) for ws in combinations(nodos, w) for rs in combinations(nodos, r))

assert siempre_se_solapan(5, 3, 3)          # R + W = 6 > 5
assert siempre_se_solapan(3, 2, 2)          # el clásico de 3 réplicas
assert not siempre_se_solapan(5, 2, 3)      # R + W = 5 = N: hay lecturas que se pierden la escritura
assert siempre_se_solapan(5, 5, 1)          # escribir en todas, leer de una
assert not siempre_se_solapan(3, 1, 1)
for n, w, r in [(3, 2, 2), (5, 3, 3), (5, 2, 4), (5, 4, 2)]:
    print(f"N={n} W={w} R={r}  R+W>N: {r + w > n}   tolera {n - w} caídas al escribir y {n - r} al leer")
```
Con **R = W = 1** (rápido) hay lecturas obsoletas; con **W = N** una sola réplica caída bloquea las escrituras. El Lab 2 te hace construir el almacén y *demostrar* ambos comportamientos.

**Hermanos y conflictos.** Si dos clientes escriben en paralelo sobre réplicas distintas, el sistema guarda ambas versiones con sus vectores y la aplicación decide. Tres estrategias, de menos a más segura: **LWW** (se queda la marca mayor; pierde datos), **fusión por la aplicación** (unir carritos), **CRDTs** (estructuras cuya fusión matemática ya converge).

**CRDTs (Conflict-free Replicated Data Types).** La idea central: si `fusionar` es **conmutativo, asociativo e idempotente**, el orden y la duplicación de mensajes no importan y todas las réplicas convergen sin coordinación. Ejemplos del Lab 2: contador de solo crecimiento (un casillero por nodo; fusión = máximo), contador con altas y bajas (dos contadores), registro LWW, y el **OR-Set** (cada alta lleva una etiqueta única; el borrado solo elimina las etiquetas observadas, así una alta concurrente sobrevive). Se usan en Redis Enterprise, Riak, colaboración en tiempo real (Figma, editores de texto) y *offline-first*.

## 6. Particionado (sharding)

Cuando los datos o el tráfico no caben en una máquina se **parte** el conjunto de claves entre nodos.

| Estrategia | Cómo | Bueno para | Problema |
|---|---|---|---|
| **Por rango** | `[a–f]`, `[g–m]`… | Consultas por rango (HBase, Spanner) | **Puntos calientes** (todas las escrituras recientes caen en el último rango) |
| **Por hash** `hash(k) % N` | Reparto uniforme | Claves aleatorias | Añadir un nodo **reasigna casi todo** |
| **Hash consistente** | Anillo + nodos virtuales | Elasticidad: agregar/quitar nodos mueve solo ~1/N | Complejidad del anillo |
| **Directorio** | Tabla de «clave→partición» | Control total | El directorio es un punto único de fallo |

```python
import hashlib
from bisect import bisect_left, insort

def h(x):
    return int.from_bytes(hashlib.sha256(str(x).encode()).digest()[:8], "big")

class Anillo:
    def __init__(self, nodos, vnodos=100):
        self.puntos, self.dueno = [], {}
        for n in nodos:
            self.agregar(n, vnodos)
    def agregar(self, n, vnodos=100):
        for i in range(vnodos):
            p = h(f"{n}#{i}")
            self.dueno[p] = n
            insort(self.puntos, p)
    def nodo(self, clave):
        i = bisect_left(self.puntos, h(clave)) % len(self.puntos)
        return self.dueno[self.puntos[i]]

claves = [f"u{i}" for i in range(20000)]
viejos = [f"n{i}" for i in range(10)]

# a) módulo: pasar de 10 a 11 nodos
antes = {c: h(c) % 10 for c in claves}
despues = {c: h(c) % 11 for c in claves}
mod_movidas = sum(antes[c] != despues[c] for c in claves) / len(claves)

# b) anillo: pasar de 10 a 11 nodos
anillo = Anillo(viejos)
a = {c: anillo.nodo(c) for c in claves}
anillo.agregar("n10")
b = {c: anillo.nodo(c) for c in claves}
anillo_movidas = sum(a[c] != b[c] for c in claves) / len(claves)
solo_hacia_el_nuevo = all(b[c] == "n10" for c in claves if a[c] != b[c])

print(f"módulo: {mod_movidas:.0%} de las claves cambian de nodo; anillo: {anillo_movidas:.0%}")
assert mod_movidas > 0.85 and 0.04 < anillo_movidas < 0.16 and solo_hacia_el_nuevo
```
**Detalles de producción.** *Claves calientes* (un famoso, un producto en oferta): el reparto por hash no ayuda si **una** clave concentra el tráfico → réplicas de lectura, caché local, o dividir la clave (`clave#0…#9`). *Rebalanceo*: mover datos consume red y disco; se hace con límites de velocidad. *Particiones fijas* (muchas más particiones que nodos, como Cassandra/Kafka/Elasticsearch) hacen que «agregar un nodo» sea mover particiones enteras. *Consultas entre particiones* (JOIN, índices secundarios) son caras: modela los datos para que lo que se consulta junto viva junto.

**Estructuras probabilísticas.** Un **filtro de Bloom** responde «¿está este elemento?» con *«seguro que no»* o *«probablemente sí»* usando un puñado de bits: 1 000 elementos al 1 % de falsos positivos caben en unos 1,2 kB. Se usa para evitar viajes a disco o a otro nodo (LSM-trees, Cassandra, Chrome Safe Browsing). El Lab 1 te hace derivar `m` y `k` y verificar la tasa empírica.

## 7. Consenso

**El problema.** Varios nodos proponen valores y deben **decidir uno solo** de modo que: *acuerdo* (todos deciden lo mismo), *validez* (se decide un valor propuesto) y *terminación* (los nodos correctos terminan por decidir). Es la base de: elegir líder, hacer *commit* atómico, mantener un registro replicado (máquina de estados replicada), cerrojos y configuración.

**FLP (1985).** En un sistema **asíncrono** donde puede caer **un solo** nodo no existe un algoritmo determinista que garantice terminación. Por eso Paxos y Raft garantizan **seguridad siempre** (nunca deciden dos valores distintos) y **vivacidad solo cuando la red se comporta** (parcialmente síncrona); los *timeouts aleatorios* rompen los empates.

**Paxos (visión).** Dos fases: *prepare/promise* (un proponente reserva un número de propuesta y se entera de lo ya aceptado) y *accept/accepted* (propone el valor). Es correcto pero notoriamente difícil de implementar (*multi-Paxos*, líderes, reconfiguración). Se usa en Spanner, Chubby y variantes en muchos sitios.

### 7.1 Raft
Diseñado para ser **comprensible**. Descompone el consenso en tres partes:

1. **Elección de líder.** Tiempo dividido en *términos* numerados. Cada nodo es *seguidor*, *candidato* o *líder*. El seguidor sin noticias del líder durante un *timeout aleatorio* (típicamente 150–300 ms) se postula: incrementa el término, vota por sí mismo y pide votos. Cada nodo vota **una vez por término** y solo por candidatos con un log **al menos tan al día**. Con mayoría, es líder y envía latidos.
2. **Replicación del log.** Los clientes hablan con el líder; este agrega la orden a su log, la envía (`AgregarEntradas`) y la **confirma** cuando está en la **mayoría**; entonces la aplica y responde. Los seguidores aceptan solo si su log **coincide** en la entrada previa; si no, el líder retrocede hasta encontrar el punto común y **sobrescribe** lo divergente.
3. **Seguridad.** La *restricción de elección* (log al día) asegura que todo líder nuevo contiene todo lo confirmado. La *regla de commit* solo cuenta réplicas de entradas **del término actual** (si no, la **Figura 8** del paper muestra cómo una entrada «confirmada» puede perderse).

```python
# ¿Cuántas caídas tolera un cluster y por qué se usan tamaños impares?
for n in range(1, 8):
    mayoria = n // 2 + 1
    print(f"n={n}  mayoría={mayoria}  tolera {n - mayoria} caída(s)")
assert [n - (n // 2 + 1) for n in range(1, 8)] == [0, 0, 1, 1, 2, 2, 3]
# 4 nodos toleran lo mismo que 3 (una caída) y cuestan más: por eso 3, 5 o 7.
assert 4 - (4 // 2 + 1) == 3 - (3 // 2 + 1)

# Dos mayorías cualesquiera se solapan en ≥ 1 nodo: de ahí sale que no puede haber dos líderes por término
from itertools import combinations
n = 5
mayorias = list(combinations(range(n), n // 2 + 1))
assert all(set(a) & set(b) for a in mayorias for b in mayorias)
```
- **Cambios de membresía** (agregar/quitar nodos) se hacen con *consenso conjunto* o de a un nodo por vez: cambiar de golpe puede crear dos mayorías disjuntas.
- **Compactación (snapshots):** el log crece sin límite; periódicamente se guarda una *foto* del estado y se descarta el prefijo.
- **Lecturas linealizables:** leer del líder sin más puede dar datos viejos si un nuevo líder ya existe; etcd usa *ReadIndex* o *leases*.
- **Qué hay detrás:** etcd (y por tanto **Kubernetes**), Consul, CockroachDB, TiKV y el modo KRaft de Kafka usan Raft; ZooKeeper usa ZAB, parecido.

**Tu Lab 3** implementa un nodo de Raft como máquina de estados pura (`tick`/`recibir`) y lo prueba con un **simulador determinista** que inyecta caídas, particiones y pérdida de mensajes y verifica las invariantes de seguridad **en cada paso**. Es la forma en que se prueba un algoritmo distribuido de verdad (Jepsen, FoundationDB y TigerBeetle hacen variantes de lo mismo).

### 7.2 Transacciones distribuidas
- **Commit en dos fases (2PC):** el coordinador pregunta («¿puedes confirmar?»); si **todos** votan sí, ordena confirmar. Es *bloqueante*: un participante que votó sí **no puede decidir solo** si el coordinador desaparece; mantiene sus bloqueos hasta que vuelva.
- **Sagas:** una secuencia de transacciones locales con **compensaciones** (módulo 2 y Lab 5); sacrifican aislamiento por disponibilidad.
- **Spanner/CockroachDB:** 2PC **sobre** grupos Paxos/Raft (el coordinador mismo es tolerante a fallos) + relojes de error acotado.

```python
class Participante:
    def __init__(self, nombre, vota_si=True):
        self.nombre, self.vota_si, self.estado = nombre, vota_si, "inicial"
    def preparar(self):
        self.estado = "preparado" if self.vota_si else "abortado"
        return self.vota_si
    def decidir(self, decision):
        self.estado = decision

def dos_fases(participantes, coordinador_cae_tras_votar=False):
    votos = [p.preparar() for p in participantes]
    if coordinador_cae_tras_votar:
        return None                                   # nadie comunica la decisión
    decision = "confirmado" if all(votos) else "abortado"
    for p in participantes:
        p.decidir(decision)
    return decision

ps = [Participante("a"), Participante("b")]
assert dos_fases(ps) == "confirmado"
ps = [Participante("a"), Participante("b", vota_si=False)]
assert dos_fases(ps) == "abortado" and {p.estado for p in ps} == {"abortado"}
ps = [Participante("a"), Participante("b")]
assert dos_fases(ps, coordinador_cae_tras_votar=True) is None
assert {p.estado for p in ps} == {"preparado"}        # bloqueados: ni pueden confirmar ni abortar solos
print("participantes bloqueados en 'preparado' hasta que el coordinador reaparezca")
```

---

## Errores típicos de este módulo
| Error | Por qué ocurre | Cómo evitarlo |
|---|---|---|
| Usar `time.time()` para ordenar eventos entre máquinas | Los relojes derivan y saltan | Relojes lógicos/vectores; o marcas con identificador de nodo para desempatar |
| `hash(k) % N` para repartir datos | Cambiar N reasigna ~todo | Hash consistente o particiones fijas |
| `hash()` de Python para particionar | Cambia entre procesos (`PYTHONHASHSEED`) | Un hash estable (SHA-256, MurmurHash) |
| Pensar que «el lock» protege el recurso | Un cliente pausado puede escribir con un lock caducado | **Tokens de cerrojo** verificados por el recurso |
| Pensar que CAP es «elige 2 de 3» | P no es opcional | Pregúntate qué hace tu sistema **durante** una partición |
| Reintentar sin idempotencia | Timeout ≠ «no ocurrió» | Identificador de operación (módulo 2) |
| Número par de nodos en un cluster de consenso | Mismo tolerancia, más costo, más riesgo de empate | 3, 5 o 7 |
| Dos líderes por *failover* agresivo | El líder viejo sigue vivo | Consenso para elegir, *leases*, *fencing* |
| LWW «porque es simple» con datos valiosos | Pierde escrituras con relojes desalineados | CRDT, vectores, o aceptar la pérdida de forma explícita |
| Truncar el log del seguidor ante *cualquier* mensaje | Un mensaje viejo puede borrar lo ya replicado | Truncar **solo** ante conflicto de término (Lab 3) |

## Ejercicios guiados
1. **El carrito de compras (Lab 2).** Modela con `ORSet` un carrito en dos réplicas: A agrega «leche», se sincronizan, A la quita y B (sin haber visto el borrado) vuelve a agregarla. ¿Qué contiene el carrito tras fusionar? Cambia a un conjunto «ingenuo» (unión de conjuntos con borrado directo) y explica por qué pierde la segunda alta.
2. **Calibra un quórum (Lab 2).** Para N = 5, tabula todas las parejas (R, W) y marca cuáles dan lecturas frescas. Para un servicio de perfiles (95 % lecturas) y otro de pagos (50 % escrituras, nada de lecturas obsoletas), elige R y W y justifica latencia, disponibilidad y tolerancia a caídas.
3. **Sharding de una tabla de eventos (Lab 1).** Tienes 1 000 millones de eventos por día con `(usuario, timestamp)`. Compara particionar por `timestamp` (rango), por `hash(usuario)` y por `(hash(usuario), día)`. ¿Cuál produce puntos calientes? ¿Cuál permite «últimos 30 días de un usuario» en una sola partición? Mide con el anillo del Lab 1.
4. **Rompe Raft a propósito (Lab 3).** Con tu solución verde, introduce **un** cambio a la vez (votar sin comparar logs; mayoría = ⌊N/2⌋; confirmar entradas de términos viejos; truncar siempre; votar dos veces por término) y ejecuta los tests. Anota qué prueba lo detecta y qué invariante violaba. (La solución de referencia se validó así con «mutantes».)
5. **Diagrama de secuencia.** Dibuja (Mermaid o papel) qué mensajes se intercambian en un cluster de 3 nodos desde que cae el líder hasta que un cliente logra confirmar un comando con el nuevo líder. Marca los términos, los votos y dónde actúa la restricción de «log al día».

## Preguntas de entrevista
1. Un cliente recibe *timeout* al llamar a un servicio de pagos. ¿Qué puede haber pasado y qué debe hacer?
2. Explica CAP sin decir «elige 2 de 3». ¿Qué es PACELC y por qué es más útil?
3. ¿Qué diferencia hay entre linealizabilidad y consistencia eventual? Da un caso donde la eventual **no** es aceptable.
4. ¿Cómo detectas que dos escrituras fueron concurrentes? ¿Qué haces con ellas?
5. ¿Por qué `R + W > N` garantiza lecturas frescas? ¿Y qué **no** garantiza (pista: escrituras fallidas a medias, relojes, reparaciones)?
6. ¿Qué es el *split brain* y cómo lo previenen los *fencing tokens*?
7. Explica la elección de líder en Raft. ¿Por qué los *timeouts* son aleatorios? ¿Qué impide que un candidato con log atrasado gane?
8. ¿Por qué un líder de Raft solo confirma entradas de **su** término? (Describe la Figura 8.)
9. ¿Por qué usamos 3 o 5 nodos y no 4? ¿Qué pasa con una partición 2–3 en un cluster de 5?
10. ¿Cómo evitas que agregar un nodo mueva todos tus datos? ¿Qué son los nodos virtuales y qué problema resuelven?

## Cierre del módulo
- [ ] Lab 1, Lab 2 y Lab 3 en verde (`python ejercicios/fase_05/verificar_fase_05.py` muestra 3/6 o más).
- [ ] Puedo explicar el escenario del timeout ambiguo y su solución con idempotencia.
- [ ] Puedo decir, para un sistema concreto, si es CP o AP durante una partición y qué ocurre con las escrituras.
- [ ] Sé dibujar la elección y la replicación de Raft y explicar las cuatro propiedades de seguridad.
- [ ] Tengo una tabla propia «cuándo elegir quórum, líder-seguidor o CRDT» en el Cuaderno Técnico.

⬅️ [README de la Fase](README_FASE.md) · ➡️ [Módulo 2 — Escalado, resiliencia y mensajería](modulo_02.md)
