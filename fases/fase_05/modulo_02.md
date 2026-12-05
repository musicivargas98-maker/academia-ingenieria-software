# Módulo 2 — Escalado, resiliencia y mensajería

| | |
|---|---|
| **Duración** | Semanas 6–9 (≈ 4 semanas a 20–25 h) |
| **Temas del campus (`index.html`)** | *Escalado: balanceadores, cachés distribuidas y CDN* · *Colas de mensajes y arquitecturas orientadas a eventos* (+ la parte de *circuit breakers y reintentos* de *Observabilidad y SRE*) |
| **Laboratorios** | [Lab 1 — Balanceadores](../../ejercicios/fase_05/lab01_particionado.py) (round robin ponderado, menos conexiones, potencia de dos) · [Lab 4 — Resiliencia](../../ejercicios/fase_05/lab04_resiliencia.py) · [Lab 5 — Mensajería y eventos](../../ejercicios/fase_05/lab05_mensajeria.py) |
| **Lecturas** | DDIA caps. 1, 4, 11 · *Site Reliability Engineering* (Google) caps. 21–22 (sobrecarga, fallos en cascada) · *System Design Interview* vol. 1 caps. 1–6 · *Release It!* (Nygard) · «Timeouts, retries and backoff with jitter» (Amazon Builders' Library) · documentación de Kafka y de RabbitMQ |
| **Prerrequisito** | Módulo 1; Fase 4 (APIs, idempotencia, caché con Redis, límites de tasa) |

> **Mapa mental del módulo.** Escalar no es «agregar servidores»: es **repartir la carga** (balanceo, caché, particiones), **protegerse cuando algo se rompe** (timeouts, reintentos medidos, circuit breakers, mamparos) y **desacoplar en el tiempo** (colas y eventos) para que un componente lento no arrastre a los demás.

## Mapa de laboratorios

| Concepto | Dónde se practica | Qué comprobarás |
|---|---|---|
| Round robin ponderado suave, menos conexiones, potencia de dos | Lab 1 · `RoundRobinPonderado`, `MenosConexiones`, `PotenciaDeDos` | Reparto proporcional **sin ráfagas**; carga máxima mucho menor que azar puro |
| Backoff exponencial con jitter, presupuesto de reintentos | Lab 4 · `backoff`, `reintentar`, `PresupuestoReintentos` | La «tormenta» de reintentos se corta |
| Circuit breaker, bulkhead, plazos, AIMD | Lab 4 | Estados, prueba única en semiabierto, límites estrictos |
| Ventana fija vs. deslizante | Lab 4 · `Ventana*` | La ventana fija permite 2× en el borde; la deslizante no |
| Cola con *ack*, visibilidad y DLQ | Lab 5 · `ColaMensajes` | Reentrega, recibos obsoletos, mensajes venenosos aislados |
| Log particionado y grupos de consumidores | Lab 5 · `LogParticionado`, `GrupoConsumidores` | Orden por clave, rebalanceo, *at-least-once* vs *at-most-once* |
| Idempotencia, outbox, saga, event sourcing | Lab 5 | «Exactamente una vez» efectivo con una cola ruidosa |

---

## 1. Capacidad, latencia y colas

### 1.1 Ley de Little y utilización
**L = λ · W**: la cantidad media de peticiones *en el sistema* (L) es la tasa de llegada (λ) por el tiempo medio que cada una pasa dentro (W). Con 1 000 peticiones/s y 200 ms de latencia hay **200 peticiones simultáneas** (conexiones, hilos, memoria) que alguien debe sostener. Es la base de todo dimensionamiento.

Cuando un servidor se acerca a su capacidad, la **espera en cola explota** (modelo M/M/1: tiempo en el sistema `W = 1/(μ − λ)`, con μ la capacidad):

```python
import math

mu = 100.0                                # capacidad: 100 peticiones/s  -> servicio medio 10 ms
for rho in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    lam = rho * mu
    w_ms = 1000 / (mu - lam)              # tiempo medio en el sistema
    print(f"utilización {rho:4.0%}  ->  latencia media {w_ms:7.1f} ms  ({w_ms / 10:5.1f}× el servicio)")
assert round(1000 / (mu - 0.5 * mu)) == 20          # 50 %  -> 2×
assert round(1000 / (mu - 0.9 * mu)) == 100         # 90 %  -> 10×
assert round(1000 / (mu - 0.99 * mu)) == 1000       # 99 %  -> 100×

def servidores(rps, latencia_s, concurrencia_por_servidor, utilizacion_max=0.7, redundancia=1):
    return math.ceil(rps * latencia_s / (concurrencia_por_servidor * utilizacion_max)) + redundancia
assert servidores(1000, 0.2, 50) == 7               # Little: 200 en vuelo / (50 * 0.7) = 5.7 -> 6, + 1 de reserva
```
**Regla práctica:** no planifiques por encima del **60–70 %** de utilización sostenida; el 30 % restante es el colchón contra picos y la latencia.

### 1.2 La cola de la distribución (*tail latency*)
Los percentiles altos mandan cuando una petición **depende de muchas llamadas**. Si cada una tiene un 1 % de ser lenta (p99), una petición que hace 100 llamadas en paralelo **espera a la más lenta**:

```python
p_lenta = 0.01
for fanout in (1, 10, 100, 1000):
    p = 1 - (1 - p_lenta) ** fanout
    print(f"{fanout:5d} llamadas -> {p:6.1%} de las peticiones sufren al menos una llamada lenta")
assert round(1 - 0.99 ** 100, 3) == 0.634      # 63 % de las peticiones ven el p99 de sus dependencias
```
Por eso se mide **p95/p99/p99.9**, nunca solo el promedio, y se usan técnicas como *hedging* (lanzar una segunda petición si la primera tarda más que el p95) y *timeouts* cortos.

### 1.3 Escalar vertical y horizontalmente
**Vertical:** máquina más grande (simple, tope físico, punto único de fallo). **Horizontal:** más máquinas (casi sin tope, pero exige que el servicio sea **sin estado** o que el estado se particione/replique). Un servicio *sin estado* guarda sesión, archivos y colas **fuera** de la instancia (Redis, base de datos, S3): así cualquier réplica atiende cualquier petición y puedes destruir y crear instancias sin miedo (*cattle, not pets*).

## 2. Balanceo de carga

| Nivel | Qué ve | Ejemplos | Notas |
|---|---|---|---|
| **L4** (transporte) | IP y puerto; reenvía conexiones TCP/UDP | AWS NLB, HAProxy en modo TCP, IPVS | Muy rápido; no entiende HTTP |
| **L7** (aplicación) | Cabeceras, ruta, cookies, *host* | Nginx, Envoy, AWS ALB, Traefik | Enrutado por ruta, TLS, reintentos, límites, *canary* |

**Algoritmos** (los tres últimos son el Lab 1):
- **Round robin:** turnos. Ignora la capacidad y la duración de cada petición.
- **Round robin ponderado suave:** más peso, más turnos, **intercalados** (no ráfagas).
- **Menos conexiones:** al servidor con menos conexiones activas; bueno cuando las peticiones duran distinto.
- **Potencia de dos opciones (*P2C*):** sortea **dos** servidores y usa el menos cargado. Casi tan bueno como mirar todos sin coordinación; es el predeterminado de muchos balanceadores modernos.
- **Hash (de IP o de clave):** misma clave → mismo servidor (afinidad, cachés locales). Con hash consistente, agregar un servidor no reasigna todo (módulo 1).

```python
import random
from collections import Counter

def simular(politica, servidores=20, peticiones=20000, semilla=7):
    rnd = random.Random(semilla)
    carga = Counter({f"s{i}": 0 for i in range(servidores)})
    nombres = list(carga)
    for _ in range(peticiones):
        if politica == "azar":
            elegido = rnd.choice(nombres)
        else:                                            # dos opciones
            a, b = rnd.sample(nombres, 2)
            elegido = a if carga[a] <= carga[b] else b
        carga[elegido] += 1
    return max(carga.values()) - peticiones / servidores    # exceso del más cargado sobre la media

azar, dos = simular("azar"), simular("dos")
print(f"exceso sobre la media  azar: {azar:.0f}   dos opciones: {dos:.0f}")
assert dos < 8 and azar > 3 * dos
```
**Salud y operación:** *health checks* activos (el balanceador sondea `/health`) y pasivos (saca al servidor tras N errores); **vaciado de conexiones** (*connection draining*) para quitar un servidor sin cortar peticiones en curso; *slow start* para que un servidor recién creado no reciba la carga completa de golpe; balanceo **global** (DNS/anycast) entre regiones. Un balanceador es a su vez un componente a replicar: dos balanceadores con IP virtual o DNS.

## 3. Caché

### 3.1 Dónde se cachea (de cliente a base de datos)
Navegador → **CDN** → *reverse proxy* (Nginx/Varnish) → caché de aplicación (en proceso o **Redis/Memcached**) → caché de la base de datos. Cada nivel acorta el camino y reduce carga aguas abajo, pero añade un lugar donde el dato puede estar **viejo**.

**CDN.** Red de servidores de borde cercanos al usuario que guarda contenido estático (y a veces dinámico). El origen controla el comportamiento con cabeceras: `Cache-Control: public, max-age=31536000, immutable` (archivos con *hash* en el nombre), `s-maxage` (solo CDN), `stale-while-revalidate` (sirve lo viejo mientras refresca en segundo plano), `ETag`/`If-None-Match` (revalidación con `304`). **Invalidar** es difícil: la estrategia más sólida es **cambiar la URL** (`app.3f9a1c.js`) en vez de purgar.

### 3.2 Políticas y patrones
- **Expulsión:** **LRU** (el menos usado recientemente), **LFU** (el menos frecuente), **TTL** (caducidad). El tamaño del caché debe cubrir el **conjunto de trabajo** (los datos que realmente se piden).
- **Cache-aside** (leer, y si falla cargar y guardar), **read-through** (el caché carga solo), **write-through** (escribe en caché y BD a la vez), **write-back** (escribe en caché y vuelca después: rápido y arriesgado).
- **Problemas clásicos:** *estampida* (mil peticiones recargan la misma clave caducada → *single-flight*), *penetración* (ids inexistentes golpean la BD → caché negativa o filtro de Bloom), *avalancha* (muchas claves con el **mismo TTL** caducan a la vez → añade **jitter** al TTL), *clave caliente* (una clave concentra el tráfico → réplicas de lectura o caché local), *datos obsoletos* (invalidar al escribir o aceptar TTL corto).

```python
import random
from collections import OrderedDict

class LRU:
    def __init__(self, capacidad):
        self.capacidad, self.datos = capacidad, OrderedDict()
        self.aciertos = self.fallos = 0
    def obtener(self, k, cargar):
        if k in self.datos:
            self.datos.move_to_end(k)
            self.aciertos += 1
            return self.datos[k]
        self.fallos += 1
        v = cargar(k)
        self.datos[k] = v
        if len(self.datos) > self.capacidad:
            self.datos.popitem(last=False)          # expulsa el menos usado
        return v
    @property
    def tasa_acierto(self):
        return self.aciertos / max(1, self.aciertos + self.fallos)

def zipf(n, s, rnd, cuantas):
    pesos = [1 / (i ** s) for i in range(1, n + 1)]    # pocas claves muy populares, cola larga
    return rnd.choices(range(n), pesos, k=cuantas)

rnd = random.Random(3)
trafico = zipf(10000, 1.1, rnd, 60000)
tasas = []
for tam in (10, 100, 1000, 5000):
    c = LRU(tam)
    for k in trafico:
        c.obtener(k, lambda x: x * 2)
    tasas.append(round(c.tasa_acierto, 3))
print("tamaño 10/100/1000/5000 -> tasa de acierto", tasas)
assert tasas == sorted(tasas) and tasas[0] < 0.5 and tasas[2] > 0.75     # rendimientos decrecientes

# TTL con jitter: sin él, todo caduca a la vez (avalancha)
ttl = 300
sin_jitter = {ttl for _ in range(1000)}
con_jitter = {round(ttl * rnd.uniform(0.9, 1.1)) for _ in range(1000)}
assert len(sin_jitter) == 1 and len(con_jitter) > 50
```
La distribución real de las peticiones (**ley de potencias**) es lo que hace rentable un caché pequeño: unas pocas claves populares concentran la mayoría del tráfico.

## 4. Protegerse de la sobrecarga

### 4.1 Limitar la tasa
- **Cubeta de fichas (*token bucket*):** permite ráfagas hasta la capacidad y una tasa media sostenida. Es la más usada (API gateways, Stripe).
- **Cubeta con fuga (*leaky bucket*):** salida a ritmo constante; suaviza.
- **Ventana fija:** simple, pero permite **2× el límite** en el borde entre dos ventanas.
- **Ventana deslizante (log o contador):** sin ese defecto; el contador aproxima con O(1) de memoria.
- Dónde: en el borde (gateway), por cliente/clave de API/IP, **y** dentro (cada servicio protege su cola). Responde `429` con `Retry-After`. En un cluster, el contador vive en **Redis** (con la atomicidad de `INCR`+`EXPIRE` o un script Lua).

```python
class VentanaFija:
    def __init__(self, limite, ventana):
        self.limite, self.ventana, self.n, self.idx = limite, ventana, 0, None
    def permitir(self, t):
        idx = int(t // self.ventana)
        if idx != self.idx:
            self.idx, self.n = idx, 0
        if self.n >= self.limite:
            return False
        self.n += 1
        return True

class VentanaLog:
    def __init__(self, limite, ventana):
        self.limite, self.ventana, self.marcas = limite, ventana, []
    def permitir(self, t):
        self.marcas = [m for m in self.marcas if m > t - self.ventana]
        if len(self.marcas) >= self.limite:
            return False
        self.marcas.append(t)
        return True

# 10 peticiones justo antes y 10 justo después del cambio de ventana (límite 5 por 10 s)
tiempos = [9.90 + i * 0.001 for i in range(10)] + [10.00 + i * 0.001 for i in range(10)]
fija, log = VentanaFija(5, 10), VentanaLog(5, 10)
a_fija = sum(fija.permitir(t) for t in tiempos)
a_log = sum(log.permitir(t) for t in tiempos)
print(f"aceptadas en 0,1 s  ventana fija: {a_fija}   ventana deslizante: {a_log}")
assert (a_fija, a_log) == (10, 5)
```

### 4.2 Contrapresión y *load shedding*
Si llegan más peticiones de las que puedes atender, **algo** se va a descartar; la pregunta es *qué y cuándo*. Mejor **rechazar rápido** lo que no cabe (`503` o `429` en milisegundos) que aceptarlo todo y responder tarde a todos. Técnicas: **colas acotadas** (nunca infinitas), **contrapresión** (el consumidor lento hace que el productor frene: TCP, *streams* reactivos), **descartar por prioridad** (los pagos antes que las analíticas), y **límites de concurrencia adaptativos** (AIMD del Lab 4). Una cola infinita solo convierte una sobrecarga en latencia infinita y memoria agotada.

## 5. Resiliencia: no fallar en cascada

Los fallos en cascada nacen de **reaccionar mal** a un fallo local: reintentos que multiplican la carga, hilos esperando un servicio muerto, un componente lento que acapara todos los recursos.

### 5.1 Timeouts y plazos
Toda llamada de red lleva **timeout** (el predeterminado de muchas bibliotecas es *infinito*). Pero tres timeouts de 5 s en cadena son 15 s: usa un **plazo** (*deadline*) global propagado, y cada eslabón gasta del mismo presupuesto (`Plazo.hijo()` del Lab 4).

### 5.2 Reintentos bien hechos
Reintenta solo lo **transitorio e idempotente**; usa **backoff exponencial con jitter**; limita intentos; y mide un **presupuesto**. Sin esto los reintentos *amplifican* el problema:

```python
def amplificacion(p_fallo, reintentos):
    """Tráfico efectivo por cada petición lógica si cada intento falla con probabilidad p_fallo."""
    return sum(p_fallo ** k for k in range(reintentos + 1))

for p in (0.01, 0.1, 0.5, 0.9):
    print(f"fallo {p:4.0%}  con 3 reintentos -> {amplificacion(p, 3):.2f}× el tráfico original")
assert round(amplificacion(0.5, 3), 3) == 1.875        # en plena degradación, +87 % de carga justo cuando menos puede
assert amplificacion(0.01, 3) < 1.011                  # en tiempos normales es casi gratis
# Si además cada capa (gateway -> servicio -> base de datos) reintenta 3 veces, se MULTIPLICA:
assert round(amplificacion(0.5, 3) ** 3, 1) == 6.6

# Presupuesto: reintentos <= 10 % de las peticiones (+ un mínimo)
peticiones, minimo, ratio = 1000, 10, 0.10
maximo_reintentos = minimo + ratio * peticiones
assert maximo_reintentos == 110 and (peticiones + maximo_reintentos) / peticiones == 1.11

# Backoff exponencial con jitter completo, tope de 30 s
import random
rnd = random.Random(1)
def espera(k, base=0.1, tope=30.0):
    return rnd.random() * min(tope, base * 2 ** k)
esperas = [espera(k) for k in range(10)]
assert all(0 <= e <= min(30.0, 0.1 * 2 ** k) for k, e in enumerate(esperas))
```
El jitter importa más de lo que parece: sin él, mil clientes que fallaron a la vez reintentan **a la vez**, otra vez, en 100 ms, 200 ms, 400 ms… (una «manada atronadora»).

### 5.3 Circuit breaker y mamparos
- **Circuit breaker** (cortacircuitos): tras N fallos seguidos **abre** y rechaza al instante durante un tiempo; luego deja pasar *una* prueba (*semiabierto*) y cierra si funciona. Protege al servicio dependiente (le da respiro) y a ti (no gastas hilos esperando).
- **Bulkhead** (mamparo): un *pool* o límite de concurrencia **por dependencia**; una dependencia lenta agota *su* compartimento, no todos tus hilos.
- **Degradación elegante** (*fallback*): si falla el servicio de recomendaciones, muestra los más vendidos; si falla el caché, ve a la BD con límites. Decide *de antemano* qué se sacrifica.

```python
class Breaker:
    def __init__(self, umbral=5):
        self.umbral, self.fallos, self.abierto = umbral, 0, False
    def llamar(self, fn):
        if self.abierto:
            raise RuntimeError("circuito abierto")           # falla rápido, sin tocar al servicio
        try:
            r = fn()
            self.fallos = 0
            return r
        except ConnectionError:
            self.fallos += 1
            if self.fallos >= self.umbral:
                self.abierto = True
            raise

llegadas_al_servicio = []
def servicio_caido():
    llegadas_al_servicio.append(1)
    raise ConnectionError("servicio caído")

b = Breaker(umbral=5)
rechazadas = 0
for _ in range(1000):
    try:
        b.llamar(servicio_caido)
    except ConnectionError:
        pass
    except RuntimeError:
        rechazadas += 1
print(f"llegaron al servicio caído: {len(llegadas_al_servicio)}   rechazadas al instante: {rechazadas}")
assert (len(llegadas_al_servicio), rechazadas) == (5, 995)
```
(La versión completa —semiabierto con una sola prueba, excepciones ajenas, reloj inyectable, hilos— es el Lab 4.)

## 6. Mensajería y arquitecturas orientadas a eventos

### 6.1 Por qué una cola
Entre un productor y un consumidor, una cola da: **desacoplamiento temporal** (el consumidor puede estar caído un rato), **absorción de picos** (la cola crece, el consumidor trabaja a su ritmo: *nivelación de carga*), **reintentos** y **escalado** (más consumidores en paralelo). Cuesta: latencia, complejidad, y una pregunta nueva: *¿qué pasa cuando un mensaje se procesa dos veces o nunca?*

### 6.2 Cola de mensajes frente a log de eventos
| | **Cola** (RabbitMQ, SQS) | **Log particionado** (Kafka, Redpanda, Kinesis) |
|---|---|---|
| Lectura | El mensaje **se borra** al confirmarse | El mensaje **se conserva** (retención por tiempo/tamaño); cada lector lleva su **offset** |
| Reproducir | No | **Sí** (releer desde un offset: reprocesar, nuevos consumidores, depurar) |
| Orden | Por cola (y con reintentos se pierde) | **Por partición** (clave → partición) |
| Escala de consumo | Muchos consumidores compiten por los mensajes | **Un consumidor por partición** dentro de un grupo |
| Mejor para | Tareas/trabajos (enviar correo, generar PDF) | Flujos de eventos, integración, analítica, *event sourcing* |

- **RabbitMQ (AMQP):** productores publican a un *exchange* que enruta a colas según reglas (`direct`, `topic` con comodines `pedidos.*.creado`, `fanout`). Conceptos: *ack*/*nack*, *prefetch* (cuántos mensajes sin confirmar tiene un consumidor: controla la contrapresión), *dead-letter exchange*.
- **Kafka:** temas con **particiones**; cada partición es un log replicado (líder + seguidores, *ISR*); los productores eligen partición por clave; los consumidores de un **grupo** se reparten las particiones; el *lag* mide cuánto van atrasados. Durabilidad: `acks=all` + `min.insync.replicas`; productor idempotente (`enable.idempotence`) y transacciones para «exactamente una vez» **dentro de Kafka**. ⚠️ (no ejecutado aquí.)

### 6.3 Semánticas de entrega
- **A lo sumo una vez:** confirmar *antes* de procesar. Se pierde si el consumidor cae. (Cuando perder es aceptable: métricas.)
- **Al menos una vez:** confirmar *después* de procesar. Se duplica si el consumidor cae entre procesar y confirmar. **El predeterminado sensato.**
- **Exactamente una vez:** en una red **no existe** como garantía de transporte. Se logra como *efecto*: **al menos una vez + consumidor idempotente** (o transacciones que unen el efecto y el *offset* en un mismo sistema).

```python
import random

class Cola:
    """Visibilidad: lo recibido y no confirmado vuelve a la cola en el siguiente 'tick'."""
    def __init__(self):
        self.pendientes, self.en_vuelo, self.n = [], {}, 0
    def enviar(self, cuerpo, dedup=None):
        self.n += 1
        self.pendientes.append((f"m{self.n}", cuerpo))
    def recibir(self):
        if not self.pendientes:
            return None
        m = self.pendientes.pop(0)
        self.en_vuelo[m[0]] = m
        return m
    def confirmar(self, mid):
        self.en_vuelo.pop(mid, None)
    def tick(self):                                        # venció la visibilidad
        self.pendientes = list(self.en_vuelo.values()) + self.pendientes
        self.en_vuelo.clear()

def correr(idempotente, semilla=5):
    rnd, cola = random.Random(semilla), Cola()
    saldo, vistos = 0, set()
    for _ in range(20):
        cola.enviar(10)                                    # 20 depósitos de 10
    while cola.pendientes or cola.en_vuelo:
        m = cola.recibir()
        if m is None:
            cola.tick()
            continue
        mid, monto = m
        if not (idempotente and mid in vistos):
            saldo += monto                                 # el efecto
            vistos.add(mid)
        if rnd.random() < 0.4:                             # el consumidor «muere» antes de confirmar
            cola.tick()
        else:
            cola.confirmar(mid)
    return saldo

assert correr(idempotente=True) == 200                     # exacto: 20 × 10
assert correr(idempotente=False) > 200                     # duplicados: cobros de más
print("saldo con idempotencia:", correr(True), "· sin ella:", correr(False))
```

### 6.4 Orden, particiones y *lag*
Dentro de una partición el orden se conserva; entre particiones, no. Si necesitas orden por entidad (todos los eventos de una cuenta), **la clave de partición es la cuenta**. Más particiones = más paralelismo de consumo, pero **no se pueden reducir** y cada una cuesta recursos. **Lag creciente** = los consumidores no dan abasto: escala consumidores (hasta el número de particiones) u optimiza el procesamiento. Alerta sobre el *lag*, no sobre la CPU.

### 6.5 Mensajes venenosos y DLQ
Un mensaje que **siempre** falla (JSON corrupto, bug) bloquea una cola ordenada o la satura de reintentos. Se limita el número de entregas y, al superarlo, va a la **DLQ** (*dead-letter queue*) para inspección manual y *redrive* cuando se corrija el bug. Monitorea el **tamaño de la DLQ**: debe ser ~0.

### 6.6 Patrones de eventos
- **Notificación de evento** (`PedidoCreado {id}`: avisa; quien quiere detalles pregunta), **transferencia de estado** (el evento lleva los datos: el consumidor no consulta de vuelta), **event sourcing** (los eventos **son** la fuente de verdad; el estado es un plegado; concurrencia optimista con `version_esperada`, Lab 5), **CQRS** (modelos distintos para escribir y para leer, sincronizados con eventos).
- **Outbox transaccional** (el problema de la doble escritura): *«guardar en la BD y publicar a Kafka»* no es atómico. Se guarda el evento **en la misma transacción** que el cambio y un proceso aparte lo publica:

```python
import sqlite3, json

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, total INTEGER NOT NULL CHECK (total > 0))")
conn.execute("CREATE TABLE outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT, payload TEXT, publicado INTEGER DEFAULT 0)")
conn.commit()

def crear_pedido(pid, total):
    with conn:                                             # UNA transacción: o ambas filas o ninguna
        conn.execute("INSERT INTO pedidos VALUES (?, ?)", (pid, total))
        conn.execute("INSERT INTO outbox (tipo, payload) VALUES (?, ?)", ("pedido.creado", json.dumps({"id": pid, "total": total})))

crear_pedido(1, 500)
try:
    crear_pedido(2, -5)                                    # viola el CHECK: no debe quedar evento huérfano
except sqlite3.IntegrityError:
    pass
assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 1

publicados = []
def despachar(publicar):
    for eid, tipo, payload in conn.execute("SELECT id, tipo, payload FROM outbox WHERE publicado = 0 ORDER BY id").fetchall():
        publicar(tipo, json.loads(payload))                # si falla, el evento sigue pendiente
        with conn:
            conn.execute("UPDATE outbox SET publicado = 1 WHERE id = ?", (eid,))

despachar(lambda t, p: publicados.append((t, p["id"])))
assert publicados == [("pedido.creado", 1)]
despachar(lambda t, p: publicados.append("duplicado"))     # nada pendiente: no republica
assert publicados == [("pedido.creado", 1)]
```
Si el proceso muere **después** de publicar y **antes** de marcar, el evento se publica dos veces: por eso el consumidor debe ser idempotente.
- **Saga** (transacción distribuida sin 2PC): cada paso tiene una **compensación**; si uno falla, se compensan los anteriores en orden inverso. *Coreografía* (cada servicio reacciona a eventos: acoplamiento difuso) u *orquestación* (un coordinador explícito: más fácil de entender y depurar). Las compensaciones son semánticas, no «deshacer» (reembolsar ≠ no haber cobrado) y deben ser idempotentes.

## 7. De monolito a microservicios (con criterio)

**Monolito modular:** un solo despliegue con módulos de límites claros. Empieza aquí: despliegue simple, transacciones locales, depuración fácil. **Microservicios:** servicios desplegables por separado, cada uno **dueño de sus datos**. Ventajas: equipos autónomos, escalado selectivo, aislamiento de fallos, tecnologías por servicio. Costos: red (latencia, fallos parciales), consistencia eventual, observabilidad, versionado de contratos, coste operativo y cognitivo.

- Señales para partir: equipos que se pisan, módulos con perfiles de escalado muy distintos, ciclos de despliegue incompatibles. **No** partas «por moda».
- **Monolito distribuido** (el antipatrón): servicios que comparten base de datos o que deben desplegarse juntos: tienes todo el costo y ninguna ventaja.
- **API Gateway:** punto de entrada (autenticación, límites de tasa, enrutado, agregación). **Descubrimiento de servicios:** DNS interno / Kubernetes `Service`. **Malla de servicios** (Istio, Linkerd): reintentos, *timeouts*, mTLS y trazas en un *sidecar* ⚠️.
- **Comunicación:** síncrona (REST/gRPC: simple, acopla en el tiempo y la disponibilidad) frente a asíncrona (eventos: desacopla, complica el razonamiento). Regla: **comandos** críticos y consultas, síncronos con *timeouts* y *breakers*; **hechos** que otros quieren observar, eventos.
- **Contratos:** versiona las APIs/eventos con compatibilidad hacia atrás (agregar campos opcionales, nunca cambiar el significado) y prueba **contratos** entre equipos (*consumer-driven contract tests*).

---

## Errores típicos de este módulo
| Error | Por qué ocurre | Cómo evitarlo |
|---|---|---|
| Medir solo la latencia media | Lo que sufre el usuario es el percentil alto, y se amplifica con el *fan-out* | p95/p99/p99.9 y SLO por percentil |
| Operar a 90–100 % de utilización | La espera crece sin cota (M/M/1) | Planificar a 60–70 % |
| Reintentos sin jitter ni presupuesto | Sincronizan a los clientes y multiplican la carga | Backoff exponencial + jitter + presupuesto + un solo nivel que reintenta |
| Reintentar operaciones no idempotentes | Timeout ≠ «no se ejecutó» | `Idempotency-Key` / id de operación |
| Timeouts infinitos o en cascada | Un servicio colgado agota hilos | Plazos propagados, mamparos, *breakers* |
| Colas sin límite | Convierten sobrecarga en memoria agotada y latencia infinita | Colas acotadas y *load shedding* |
| Confirmar el mensaje antes de procesarlo | Se pierde si el consumidor cae | Confirmar **después**, con idempotencia |
| Asumir «exactamente una vez» | No existe en la red | Idempotencia en el consumidor |
| Guardar en BD y luego publicar sin outbox | Doble escritura no atómica | Outbox transaccional |
| Un único TTL para todo el caché | Avalancha de recargas | Jitter en el TTL, *single-flight* |
| Partir en microservicios compartiendo la BD | Monolito distribuido | Cada servicio dueño de sus datos o un monolito modular |
| Orden global asumido en un log particionado | Solo hay orden por partición | La clave de partición es la entidad cuyo orden importa |

## Ejercicios guiados
1. **Reparte sin ráfagas (Lab 1).** Implementa el round robin ponderado suave con pesos 5/1/1 y mide la **racha más larga** de un mismo servidor frente a un round robin ponderado ingenuo (`aaaaabc`). Explica por qué importa para una caché de CPU o una conexión TCP caliente.
2. **Simula una tormenta (Lab 4).** Escribe un simulador con un servidor de capacidad 100 rps y 90 clientes lógicos/s con reintentos fijos de 3 y *sin* jitter; reduce la capacidad a 70 rps durante 5 s y vuelve a 100. Compara el tiempo de recuperación **con** backoff+jitter, **con** presupuesto y con un circuit breaker.
3. **Un limitador distribuido (Lab 4 + Redis).** Diseña (diagrama + pseudocódigo) un limitador de ventana deslizante con Redis (`ZADD`/`ZREMRANGEBYSCORE` o contadores por subventana). ¿Qué pasa si Redis cae? Decide *fail-open* o *fail-closed* y justifica.
4. **El carrito de la compra con eventos (Lab 5).** Modela con `AlmacenEventos` un pedido (`creado`, `pagado`, `enviado`, `cancelado`), reconstruye su estado con un reductor y simula dos escritores concurrentes con `ConflictoVersion`. ¿Qué haces ante el conflicto: reintentar o rechazar? Depende del evento: razónalo.
5. **Saga de una reserva de viaje (Lab 5).** Pasos: reservar vuelo → reservar hotel → cobrar. Implementa la saga con compensaciones y fuerza un fallo en cada paso; añade una compensación que **también falla** y decide qué hace el sistema (alerta, reintento, cola de revisión manual).
6. **Kafka en papel (⚠️ sin ejecutar).** Para un sistema de pedidos con 200 000 eventos/s y 12 consumidores, elige número de particiones, clave de partición, `acks`, y qué ocurre en un rebalanceo. Usa `LogParticionado` y `GrupoConsumidores` del Lab 5 para comprobar tus hipótesis sobre el orden.

## Preguntas de entrevista
1. Explica la Ley de Little con un ejemplo y úsala para dimensionar un servicio.
2. ¿Por qué un servidor al 95 % de CPU es una mala idea aunque «aguante»?
3. Diferencia entre balanceo L4 y L7; ¿cuándo elegirías *least connections* o *power of two choices*?
4. ¿Qué es una estampida de caché y cómo la evitas? ¿Y una avalancha?
5. ¿Cómo diseñarías un *rate limiter* para una API pública con millones de clientes? (Algoritmo, dónde vive el estado, qué devuelve, qué pasa si falla.)
6. Describe los tres estados de un circuit breaker. ¿Por qué solo una llamada de prueba en el estado semiabierto?
7. ¿Por qué los reintentos pueden empeorar una caída? ¿Qué cuatro técnicas los hacen seguros?
8. ¿Qué garantiza «al menos una vez» y qué exige del consumidor? ¿Por qué «exactamente una vez» es un mito de transporte?
9. Compara RabbitMQ y Kafka: modelo, orden, reproducción, casos de uso.
10. ¿Qué es el patrón outbox y qué problema resuelve? ¿Qué defecto le queda?
11. Saga coreografiada frente a orquestada: ventajas y fallos típicos.
12. «Queremos pasar a microservicios»: ¿qué preguntas haces antes de aceptar?

## Cierre del módulo
- [ ] Labs 1 (balanceadores), 4 y 5 en verde (`verificar_fase_05.py` muestra 5/6 o más junto a los del módulo 1).
- [ ] Puedo calcular concurrencia con la Ley de Little y explicar la curva de latencia frente a utilización.
- [ ] Sé configurar y justificar reintentos seguros (backoff, jitter, presupuesto, idempotencia).
- [ ] Puedo diseñar un flujo con cola/log, elegir semántica de entrega, DLQ y orden por clave.
- [ ] Tengo un esquema propio «outbox + consumidor idempotente + saga» en el Cuaderno Técnico.

⬅️ [Módulo 1 — Datos distribuidos y consenso](modulo_01.md) · ➡️ [Módulo 3 — Contenedores, Kubernetes, IaC y CI/CD](modulo_03.md)
