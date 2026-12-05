# Módulo 4 — Observabilidad, SRE, System Design y Proyecto

| | |
|---|---|
| **Duración** | Semanas 14–16 (+ colchón hasta la 18). ≈ 3–5 semanas a 20–25 h |
| **Temas del campus (`index.html`)** | *Observabilidad y SRE* · *System design: método, estimación y casos* · *Proyecto: plataforma distribuida de procesamiento asíncrono* |
| **Laboratorios** | [Lab 6 — Plataforma](../../ejercicios/fase_05/lab06_plataforma.py) (SLO, presupuesto de error, tasa de quema, métricas estilo Prometheus, cuantiles de histogramas, capacidad) · repaso de los Labs 4 y 5 en el proyecto |
| **Lecturas** | *Site Reliability Engineering* y *The Site Reliability Workbook* (gratis en sre.google) · *Observability Engineering* (Majors et al.) · *System Design Interview* vols. 1 y 2 (Alex Xu) · *DDIA* cap. 12 · System Design Primer · ByteByteGo · *Release It!* · [Plantilla de postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md) · [Plantilla de Design Doc](../../plantillas_big_tech/DESIGN_DOC_RFC.md) |
| **Prerrequisito** | Módulos 1–3 |

> **Mapa mental del módulo.** Un sistema distribuido **siempre** está parcialmente roto. Lo que distingue a un equipo senior es (1) **saberlo** antes que los usuarios (observabilidad), (2) tener un **objetivo cuantificado** de qué es «suficientemente bueno» (SLO) y (3) poder **diseñar** el sistema con números en la mano (estimación) y, finalmente, **construirlo** (el proyecto). Este módulo cierra la fase.

## Mapa de laboratorios

| Concepto | Dónde se practica | Qué comprobarás |
|---|---|---|
| Presupuesto de error, tasa de quema, alertas multiventana | Lab 6 · `minutos_permitidos`, `tasa_quema`, `debe_alertar`, `dias_hasta_agotar` | 99,9 % = 43,2 min/30 días; el umbral exacto con `float` |
| Disponibilidad compuesta y capacidad | Lab 6 · `disponibilidad_serie/paralelo`, `servidores_necesarios` | La cadena es más débil que su eslabón más débil |
| Contadores, gauges, histogramas, exposición de texto | Lab 6 · `Registro`, `parsear_exposicion` | Formato Prometheus, escape, ida y vuelta |
| Cuantiles desde cubetas, `rate()` con reinicios | Lab 6 · `Histograma.cuantil`, `tasa` | Interpolación lineal y reinicio del contador |
| Núcleo del proyecto: cola + reintentos + DLQ + idempotencia | Labs 4 y 5 | El «especificación ejecutable» del proyecto (sección 4) |

---

## 1. Observabilidad

**Monitoreo** responde a preguntas que ya conocías («¿está arriba?»); **observabilidad** es poder responder preguntas **nuevas** sobre el comportamiento interno a partir de lo que el sistema emite («¿por qué los usuarios de Chile con la app 4.2 tienen 3× latencia en el checkout?»). Se apoya en tres señales:

| Señal | Qué es | Bueno para | Costo/riesgo |
|---|---|---|---|
| **Logs** | Eventos discretos con contexto | Depurar un caso concreto | Volumen; datos sensibles |
| **Métricas** | Números agregados en el tiempo | Tendencias, alertas, SLOs; **baratas** | Poca dimensión (pierden el detalle); **cardinalidad** |
| **Trazas** | El camino de **una** petición por todos los servicios | Encontrar **dónde** se va el tiempo | Muestreo; instrumentación |

### 1.1 Logs estructurados
Un log que es una **línea de texto libre** no se puede consultar. Emite **JSON**, un evento por línea, con campos estables: marca de tiempo, nivel, servicio, **`trace_id`/`request_id`** (para unir logs de servicios distintos), usuario/tenant (como identificador, no datos personales) y el mensaje. Reglas: niveles con sentido (`ERROR` = alguien debe actuar), nunca *logs* de contraseñas, tokens o tarjetas (el filtro de secretos del Lab 5 de la Fase 4 también aplica aquí), `stdout` en contenedores (el agente los recoge), y **muestreo** para lo muy frecuente.

```python
import io, json, logging, contextvars

request_id = contextvars.ContextVar("request_id", default="-")

class JsonFormatter(logging.Formatter):
    def format(self, record):
        evento = {"t": round(record.created, 3), "nivel": record.levelname, "servicio": "api",
                  "request_id": request_id.get(), "msg": record.getMessage()}
        evento.update(getattr(record, "extra_campos", {}))
        return json.dumps(evento, ensure_ascii=False, sort_keys=True)

flujo = io.StringIO()
manejador = logging.StreamHandler(flujo)
manejador.setFormatter(JsonFormatter())
log = logging.getLogger("demo")
log.addHandler(manejador); log.setLevel(logging.INFO); log.propagate = False

def atender(rid):
    token = request_id.set(rid)                          # el id viaja con la petición, sin pasarlo a mano
    try:
        log.info("pedido recibido", extra={"extra_campos": {"tenant": "acme"}})
        log.warning("pago lento", extra={"extra_campos": {"ms": 950}})
    finally:
        request_id.reset(token)

atender("req-1"); atender("req-2")
lineas = [json.loads(l) for l in flujo.getvalue().splitlines()]
assert len(lineas) == 4 and {l["request_id"] for l in lineas} == {"req-1", "req-2"}
assert [l["msg"] for l in lineas if l["request_id"] == "req-2"] == ["pedido recibido", "pago lento"]   # se reconstruye una petición
print(flujo.getvalue().splitlines()[0])
```

### 1.2 Métricas: qué medir
- **Cuatro señales doradas (Google SRE):** **latencia** (separa éxitos de errores: un error rápido engaña), **tráfico**, **errores**, **saturación** (cuán lleno está el recurso más limitado).
- **Método RED** (servicios): *Rate*, *Errors*, *Duration*. **Método USE** (recursos): *Utilization*, *Saturation*, *Errors*.
- **Tipos** (Lab 6): *contador* (solo sube), *gauge* (sube y baja), *histograma* (cubetas acumulativas: permite calcular percentiles **y agregarlos** entre instancias; los percentiles precalculados **no** se pueden promediar).
- **Cardinalidad:** cada combinación única de etiquetas es una **serie** nueva. `metodo` (5 valores) y `codigo` (10) están bien; **`user_id` o `url` con parámetros como etiqueta destruye tu base de métricas** (millones de series). Para eso están los logs y las trazas.

```python
import bisect, random

class Histograma:
    def __init__(self, limites):
        self.limites, self.cuentas, self.total = sorted(limites), [0] * (len(limites) + 1), 0
    def observar(self, v):
        self.cuentas[bisect.bisect_left(self.limites, v)] += 1
        self.total += 1
    def cuantil(self, q):
        rango, acumulado = q * self.total, 0
        for i, limite in enumerate(self.limites):
            previo = acumulado
            acumulado += self.cuentas[i]
            if acumulado >= rango and self.cuentas[i]:
                inferior = self.limites[i - 1] if i else 0.0
                return inferior + (limite - inferior) * (rango - previo) / self.cuentas[i]
        return self.limites[-1]

rnd = random.Random(4)
muestras = [rnd.lognormvariate(-2.0, 0.6) for _ in range(30000)]          # latencias en segundos, con cola larga
h = Histograma([0.025, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0, 2.5])
for m in muestras:
    h.observar(m)
muestras.sort()
for q in (0.5, 0.9, 0.99):
    exacto, estimado = muestras[int(q * len(muestras))], h.cuantil(q)
    print(f"p{int(q * 100)}: exacto {exacto * 1000:6.1f} ms   estimado desde cubetas {estimado * 1000:6.1f} ms")
    assert abs(estimado - exacto) / exacto < 0.25
# La media engaña: la cola larga no se ve
media = sum(muestras) / len(muestras)
assert media < muestras[int(0.99 * len(muestras))] / 2
```
**Prometheus** (modelo *pull*): un servidor **raspa** (`scrape`) cada 15–60 s el endpoint `/metrics` de tus servicios (formato del Lab 6), guarda series temporales y evalúa reglas. **PromQL** ⚠️ (no ejecutado aquí):
```promql
# Tasa de peticiones por segundo, por código (ventana 5 min)
sum by (codigo) (rate(http_peticiones_total[5m]))
# Porcentaje de errores 5xx
sum(rate(http_peticiones_total{codigo=~"5.."}[5m])) / sum(rate(http_peticiones_total[5m]))
# p99 de latencia agregando TODAS las instancias (por eso se suman las cubetas, no los percentiles)
histogram_quantile(0.99, sum by (le) (rate(http_duracion_segundos_bucket[5m])))
# Saturación: lag de la cola
max(consumer_lag{grupo="workers"})
```
**Grafana** dibuja paneles y **Alertmanager** enruta/agrupa/silencia alertas. Un buen panel de servicio muestra RED + saturación + despliegues marcados; un panel de la cola muestra profundidad, *lag*, edad del mensaje más viejo y tamaño de la DLQ.

### 1.3 Trazas distribuidas
Una traza es un árbol de **spans** (cada uno con inicio, duración, atributos y su padre) que comparten un `trace_id`. Para que funcione, el contexto **viaja** en una cabecera de cada llamada: el estándar **W3C `traceparent`** es `versión-trace_id(32 hex)-span_id(16 hex)-flags(2 hex)`. **OpenTelemetry (OTel)** es el estándar abierto de instrumentación (APIs, SDKs, *collector*) para métricas, trazas y logs, agnóstico del proveedor ⚠️.

```python
import re, secrets

PATRON = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")

def nueva_traza():
    return f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01"

def hijo(traceparent):
    """El servicio receptor conserva el trace_id y crea su propio span_id."""
    m = PATRON.match(traceparent)
    if not m:
        return nueva_traza()                 # contexto inválido: se empieza una traza nueva (nunca falla la petición)
    trace_id, _, flags = m.groups()
    return f"00-{trace_id}-{secrets.token_hex(8)}-{flags}"

raiz = nueva_traza()
a = hijo(raiz)                               # gateway -> servicio de pedidos
b = hijo(a)                                  # pedidos -> servicio de pagos
tid = lambda t: PATRON.match(t).group(1)
assert tid(raiz) == tid(a) == tid(b)         # una sola traza a través de tres servicios
assert len({raiz.split("-")[2], a.split("-")[2], b.split("-")[2]}) == 3     # un span distinto en cada salto
assert tid(hijo("basura")) != tid(raiz) and PATRON.match(hijo("basura"))
```
**Muestreo:** guardar el 100 % de las trazas es caro. *Head sampling* decide al inicio (1 % al azar; barato, pero puede perder la traza lenta que te interesa). *Tail sampling* decide al final con la traza completa (conserva **todas las lentas y con error**; exige almacenar temporalmente). Una buena práctica es enlazar **métricas → trazas** (ejemplares) y **logs ↔ trazas** (`trace_id` en cada log): del síntoma («p99 alto») a la causa en tres clics.

## 2. SRE: confiabilidad con números

### 2.1 SLI, SLO, SLA y presupuesto de error
- **SLI** (indicador): una medida de la experiencia del usuario, como proporción de eventos buenos: *peticiones con éxito y < 300 ms / peticiones válidas*.
- **SLO** (objetivo): la meta interna sobre el SLI en una ventana (99,9 % en 30 días).
- **SLA** (acuerdo): el compromiso contractual con penalización; **más laxo** que el SLO (así hay margen antes de pagar).
- **Presupuesto de error** = `1 − SLO`. Con 99,9 % en 30 días son **43,2 minutos**. Mientras haya presupuesto, se lanza rápido; si se agota, se congelan cambios de riesgo y se invierte en fiabilidad. Convierte la discusión «¿lanzamos o no?» en una decisión objetiva.
- **Elige pocos SLOs y que midan al usuario** (disponibilidad y latencia del flujo crítico), no la CPU. **El 100 % es el objetivo equivocado:** cuesta infinito, ralentiza todo y el usuario no lo nota (su propia red falla más que eso).

```python
def minutos(slo, dias=30):
    return (1 - slo) * dias * 24 * 60

for slo in (0.99, 0.999, 0.9995, 0.9999, 0.99999):
    print(f"SLO {slo:.3%}: {minutos(slo):8.1f} min/mes  ({minutos(slo) * 60:9.0f} s)")
assert round(minutos(0.999), 1) == 43.2 and round(minutos(0.9999), 2) == 4.32 and round(minutos(0.99), 1) == 432.0

def tasa_quema(slo, malos, total):
    return (malos / total) / (1 - slo)

def alerta(slo, larga, corta, umbral):
    """Ambas ventanas deben superar el umbral: la larga evita falsos positivos, la corta evita seguir avisando si ya se arregló."""
    return tasa_quema(slo, *larga) >= umbral and tasa_quema(slo, *corta) >= umbral

SLO = 0.999
# Tasas de quema de SRE Workbook (ventana de 30 días): página si 14,4× durante 1 h (2 % del presupuesto) o 6× durante 6 h (5 %);
# ticket si 1× durante 3 días (10 %)
assert round(14.4 * 1 / (30 * 24), 3) == 0.02 and round(6 * 6 / (30 * 24), 2) == 0.05 and round(1 * 72 / (30 * 24), 2) == 0.10
assert alerta(SLO, (150, 10000), (20, 1000), 14.4)               # incidente real: 1,5 % de errores sostenido
assert not alerta(SLO, (150, 10000), (0, 1000), 14.4)            # ya se recuperó: no despertar a nadie
assert not alerta(SLO, (3, 10000), (20, 1000), 14.4)             # pico breve: ruido
print("a 14,4× el presupuesto mensual se agotaría en", round(30 / 14.4, 2), "días")
```
> ⚠️ **Detalle numérico:** con `float`, `0.0144 / 0.001` da `14.399999999999999`. Nunca pruebes igualdad exacta en un umbral; el Lab 6 lo documenta.

### 2.2 Alertar bien
Alerta sobre **síntomas** que el usuario sufre (tasa de quema del SLO, errores en el flujo crítico), no sobre **causas** probables (CPU al 80 %). Cada alerta que despierta a alguien debe ser **urgente, accionable y real** y llevar un **runbook** (qué significa, cómo diagnosticar, cómo mitigar, a quién escalar). Lo demás son *tickets* o paneles. La fatiga de alertas mata la guardia: si ignoras alertas, tienes un problema peor que las alertas.

### 2.3 Gestión de incidentes
1. **Detectar** (alerta) → 2. **Declarar** severidad y asignar roles: *Incident Commander* (coordina, **no** depura), *responsable de operaciones* (hace los cambios), *comunicaciones* (actualiza a las partes interesadas) y *escriba* (línea de tiempo). → 3. **Mitigar primero, investigar después** (revertir el despliegue, desviar tráfico, subir capacidad, desactivar la *flag*): restaurar el servicio antes que entender la causa raíz. → 4. **Resolver** → 5. **Postmortem sin culpa** en los días siguientes.

**Postmortem sin culpa:** documenta **qué** pasó y **por qué el sistema lo permitió**, no *quién* se equivocó. Si la causa raíz es «Juan se equivocó», la acción correctiva es inútil; si es «un solo comando puede borrar producción sin confirmación», es accionable. Contiene: resumen e impacto (cuantificado contra el SLO), línea de tiempo, **qué salió bien**, causas (técnicas y de proceso, «los 5 porqués»), dónde tuvimos suerte, y **acciones con responsable y fecha**. Usa la [plantilla](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md). Un postmortem sin acciones cerradas no sirvió.

### 2.4 Confiabilidad por diseño
- **Redundancia y composición:** dependencias **en serie** multiplican disponibilidades (tres de 99,9 % → 99,7 %); réplicas **independientes en paralelo** multiplican indisponibilidades (dos de 99 % → 99,99 %). La independencia es el supuesto frágil (misma zona, mismo despliegue, mismo bug).
- **Degradación elegante, mamparos, *timeouts*, límites, *circuit breakers*** (módulo 2).
- **Pruebas de caos:** matar instancias, inyectar latencia, cortar una dependencia **en un entorno controlado** para verificar que las defensas funcionan (Chaos Monkey, Litmus, Gremlin). No empieces en producción; empieza con una hipótesis («si muere un worker, no se pierde ningún trabajo»).
- **Trabajo repetitivo (*toil*):** lo manual, repetitivo y automatizable que escala con el servicio. SRE limita el *toil* (< 50 % del tiempo) y lo automatiza.
- **Planificación de capacidad:** Ley de Little + utilización objetivo + margen N+1/N+2 + pruebas de carga (k6, Locust) que midan **dónde se rompe** el sistema, no solo cuánto aguanta.

```python
import math

def serie(*a):      return math.prod(a)
def paralelo(*a):   return 1 - math.prod(1 - x for x in a)

def minutos(slo, dias=30):
    return (1 - slo) * dias * 24 * 60

# Un servicio que depende de gateway, API, base de datos y cola, cada uno al 99,9 %
assert round(serie(0.999, 0.999, 0.999, 0.999), 4) == 0.996                   # 99,6 %, peor que cada componente
# Una base de datos con réplica en otra zona: dos 99,5 % independientes
assert round(paralelo(0.995, 0.995), 6) == 0.999975
# Pero la API dependía de la base: el conjunto
total = serie(0.999, 0.999, paralelo(0.995, 0.995), 0.999)
print(f"disponibilidad esperada de la cadena: {total:.4%}  (≈ {minutos(total):.0f} min de caída al mes)")
assert 0.9969 < total < 0.9970
```

## 3. Diseño de sistemas (*System Design*)

### 3.1 Método en 6 pasos (45 minutos de entrevista, o un Design Doc real)
1. **Aclarar requisitos** *funcionales* (qué hace) y *no funcionales* (escala, latencia, disponibilidad, consistencia, durabilidad). **Pregunta antes de dibujar.** Define **qué queda fuera**.
2. **Estimar** (*back-of-the-envelope*): usuarios, peticiones por segundo (QPS) promedio y **pico**, almacenamiento a 5 años, ancho de banda. Los números deciden el diseño (¿una base de datos basta o hay que particionar?).
3. **API y modelo de datos:** endpoints/eventos principales, entidades, claves de acceso. El **patrón de acceso** manda sobre la normalización.
4. **Diseño de alto nivel:** diagrama con cliente, balanceador, servicios, bases de datos, cachés, colas.
5. **Profundizar** en 1–2 componentes difíciles (la parte arriesgada, no la obvia): partición, consistencia, caché, orden, hot keys.
6. **Cuellos de botella y trade-offs:** puntos únicos de fallo, qué pasa si cae X, cómo se monitorea, cómo evoluciona. **Nombra el compromiso** (*«elijo consistencia eventual aquí porque…»*).

### 3.2 Números que debes tener en la cabeza
| Magnitud | Valor (orden de magnitud) |
|---|---|
| 1 día | ≈ 86 400 s ≈ **10⁵ s**; 1 mes ≈ 2,6 · 10⁶ s |
| 1 millón de peticiones/día | ≈ **12 por segundo** |
| 2¹⁰ / 2²⁰ / 2³⁰ / 2⁴⁰ | 1 KB / 1 MB / 1 GB / 1 TB |
| Acceso a memoria | ~100 ns |
| Lectura aleatoria de SSD | ~100 µs |
| Ida y vuelta (RTT) en el mismo centro de datos | ~0,5 ms |
| Ida y vuelta entre continentes | ~100–150 ms |
| Una base de datos relacional bien configurada | miles a decenas de miles de consultas simples por segundo |
| Caché en memoria (Redis) | ~100 000 operaciones/s por nodo |
| Disponibilidad 99,9 % / 99,99 % | 8,8 h / 52,6 min al año |

Regla: **pico ≈ 2–3× el promedio**; **lectura:escritura** suele ser 10:1 a 100:1 en productos de consumo; guarda la **mayor parte en caché** si la distribución es de cola larga (módulo 2).

```python
import math

def estimar_acortador(nuevas_por_mes=100e6, lecturas_por_escritura=100, anios=5, bytes_por_registro=500, pico=3):
    seg_mes = 30 * 24 * 3600
    escrituras_s = nuevas_por_mes / seg_mes
    lecturas_s = escrituras_s * lecturas_por_escritura
    total_urls = nuevas_por_mes * 12 * anios
    almacenamiento_tb = total_urls * bytes_por_registro / 1e12
    largo_codigo = math.ceil(math.log(total_urls, 62))
    return {"escrituras_s": escrituras_s, "lecturas_s": lecturas_s, "lecturas_pico_s": lecturas_s * pico,
            "total_urls_mil_millones": total_urls / 1e9, "almacenamiento_tb": almacenamiento_tb, "largo_codigo": largo_codigo}

e = estimar_acortador()
print({k: round(v, 2) for k, v in e.items()})
assert round(e["escrituras_s"]) == 39 and round(e["lecturas_s"]) == 3858 and round(e["lecturas_pico_s"]) == 11574
assert round(e["total_urls_mil_millones"], 1) == 6.0 and round(e["almacenamiento_tb"], 1) == 3.0
assert e["largo_codigo"] == 6 and 62 ** 7 > 6e9 > 62 ** 5        # 7 caracteres base-62 sobran: 3 500 000 000 000 códigos
```

### 3.3 Cuatro casos resueltos (resumen)

**A. Acortador de URLs.** *Requisitos:* crear `corto → largo`, redirigir rápido, expirar opcionalmente, estadísticas. *Estimación:* la de arriba (~40 escrituras/s, ~4 000 lecturas/s, 3 TB: **cabe en una BD con réplicas de lectura**, y la lectura es casi 100 % acierto de caché). *Diseño:* generar un **id único** y codificarlo en base 62 (sin colisiones, sin consultar la BD); `301` (permanente, el navegador cachea, no cuentas visitas) vs `302` (temporal, cuentas cada visita); almacenamiento clave→valor; caché con LRU para los códigos populares; contador de clics **asíncrono** (cola, no en el camino crítico). *Profundizar:* ¿cómo generas ids únicos en varios servidores sin coordinarlos? → **Snowflake** (abajo). Riesgos: abuso (límites de tasa, lista negra), enumeración de códigos secuenciales (ofusca o aleatoriza).

```python
import threading

ALFABETO = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def a_base62(n):
    if n == 0:
        return ALFABETO[0]
    s = ""
    while n:
        n, r = divmod(n, 62)
        s = ALFABETO[r] + s
    return s

def de_base62(s):
    n = 0
    for c in s:
        n = n * 62 + ALFABETO.index(c)
    return n

assert [a_base62(n) for n in (0, 61, 62, 3843)] == ["0", "z", "10", "zz"]
assert all(de_base62(a_base62(n)) == n for n in (0, 1, 61, 62, 10**9, 2**63))

class Snowflake:
    """64 bits: 41 de milisegundos desde una época propia (≈ 69 años) + 10 de máquina + 12 de secuencia (4096 ids/ms/máquina)."""
    EPOCA = 1_700_000_000_000
    def __init__(self, maquina, reloj_ms):
        assert 0 <= maquina < 1024
        self.maquina, self.reloj, self.ultimo, self.sec, self.lock = maquina, reloj_ms, -1, 0, threading.Lock()
    def siguiente(self):
        with self.lock:
            ms = self.reloj()
            if ms < self.ultimo:
                raise RuntimeError("el reloj retrocedió: rechazar antes que duplicar ids")
            if ms == self.ultimo:
                self.sec = (self.sec + 1) & 0xFFF
                if self.sec == 0:                          # 4096 ids en este milisegundo: esperar al siguiente
                    while ms <= self.ultimo:
                        ms = self.reloj()
            else:
                self.sec = 0
            self.ultimo = ms
            return ((ms - self.EPOCA) << 22) | (self.maquina << 12) | self.sec

llamadas = [0]
def reloj_falso():                                          # avanza 1 ms cada 5 000 llamadas: fuerza el desbordamiento de secuencia
    llamadas[0] += 1
    return Snowflake.EPOCA + 1000 + llamadas[0] // 5000

s1, s2 = Snowflake(1, reloj_falso), Snowflake(2, reloj_falso)
ids = [g.siguiente() for _ in range(6000) for g in (s1, s2)]
assert len(ids) == len(set(ids)) == 12000                   # únicos aunque dos máquinas generan a la vez, sin hablarse
assert ids[0] < ids[-1] and (ids[0] >> 12) & 0x3FF == 1     # ordenables por tiempo y con la máquina embebida
print("ejemplo:", ids[0], "->", a_base62(ids[0]))
```

**B. Limitador de tasa distribuido.** *Requisitos:* limitar por cliente (p. ej. 100/min), baja latencia añadida, funciona con N instancias del gateway. *Diseño:* contador en **Redis** por clave (ventana deslizante con `INCR`/`EXPIRE` o *sorted sets*, o token bucket con script Lua para atomicidad); cabeceras `X-RateLimit-*` y `429` + `Retry-After`. *Trade-offs:* exactitud vs. costo (ventana fija < contador deslizante < log), **qué hacer si Redis cae** (*fail-open* con límite local aproximado vs *fail-closed*), y coherencia entre regiones (límite por región vs global). Es el Lab 4 de esta fase y el Lab 6 de la anterior.

**C. Feed de noticias (tipo red social).** El problema central es el **fan-out**: cuando A publica, ¿cómo llega a los feeds de sus seguidores?
- *Fan-out en escritura (push):* al publicar, se copia el post al feed precomputado de cada seguidor. **Lectura barata** (ya está armado), escritura cara: una celebridad con 50 M de seguidores genera 50 M de escrituras por post.
- *Fan-out en lectura (pull):* al abrir la app se combinan los posts recientes de las personas que sigo. Escritura barata, **lectura cara** y lenta.
- *Híbrido:* *push* para usuarios normales, *pull* para celebridades (se mezclan en lectura). Es lo que hacen las redes grandes.

```python
def coste(usuarios, seguidores_medios, posts_dia_usuario, aperturas_dia, seguidos_medios, celebridades, seguidores_celeb, posts_celeb):
    push_escrituras = usuarios * posts_dia_usuario * seguidores_medios + celebridades * posts_celeb * seguidores_celeb
    pull_lecturas = usuarios * aperturas_dia * seguidos_medios                     # cada apertura consulta a quienes sigo
    hibrido = usuarios * posts_dia_usuario * seguidores_medios + usuarios * aperturas_dia * min(seguidos_medios, 5)  # celebs en lectura
    return push_escrituras, pull_lecturas, hibrido

push, pull, hib = coste(usuarios=10e6, seguidores_medios=200, posts_dia_usuario=0.5, aperturas_dia=10,
                        seguidos_medios=200, celebridades=1000, seguidores_celeb=20e6, posts_celeb=5)
print(f"push {push:.2e} · pull {pull:.2e} · híbrido {hib:.2e} operaciones/día")
assert push > 1e11                       # las celebridades dominan el coste del push puro (1000 × 5 × 20M = 1e11)
assert hib < push and hib < pull * 2     # el híbrido evita ambos extremos
```
*Profundizar:* feeds precomputados en Redis (lista por usuario, truncada a N), ranking, **paginación por cursor**, invalidación al borrar un post, cola para el *fan-out*.

**D. Chat (tipo WhatsApp/Slack).** *Requisitos:* mensajes 1:1 y de grupo, entrega casi instantánea, historial, indicador de presencia, ≥ 99,99 % de disponibilidad. *Diseño:* conexiones persistentes (**WebSocket**) a *gateways* de chat (con estado: cada usuario conectado a uno); un **servicio de enrutado** (¿en qué gateway está el destinatario? mapa en Redis); mensajes **persistidos antes de confirmar** (almacén particionado por `id_conversación`, orden por **id creciente por conversación** —Snowflake/Lamport—), *ack* de entrega y lectura (idempotentes), cola para destinatarios desconectados + **notificación push** (APNs/FCM), presencia con latidos y TTL (no la persistas). *Trade-offs:* orden total por conversación vs. por usuario, grupos grandes (fan-out), cifrado de extremo a extremo (el servidor no puede indexar), reenvío tras reconexión con **ids de mensaje** para deduplicar. Cada pieza ya la construiste: colas con *ack* (Lab 5), orden por partición (Lab 5), vectores/orden causal (Lab 2), reintentos con *backoff* (Lab 4).

### 3.4 Cómo presentar un diseño
Dibuja primero **un diagrama pequeño y legible** (cajas y flechas con el flujo numerado), escribe los **números** que justifican las decisiones, **nombra explícitamente los compromisos** y di qué **no** cubres. Con 45 minutos: 5 de requisitos, 5 de estimación, 10 de diseño alto nivel, 15 de profundización, 10 de cuellos de botella/preguntas. En un Design Doc real añade alternativas descartadas, plan de migración, observabilidad y riesgos (usa la [plantilla](../../plantillas_big_tech/DESIGN_DOC_RFC.md)).

## 4. Proyecto de portafolio: Plataforma distribuida de procesamiento asíncrono

**Problema.** Construir una plataforma donde clientes envían **trabajos** (p. ej. redimensionar imágenes, generar informes PDF, validar pedidos, transcribir audio, enviar notificaciones) que se procesan **de forma asíncrona y fiable**, con escalado horizontal de *workers*, y que el operador puede **observar y operar**. Es el problema de fondo de Uber, Stripe, Shopify, GitHub Actions: aceptar trabajo rápido, ejecutarlo después, **nunca perderlo y nunca duplicar su efecto**.

**Arquitectura de referencia**
```
 Cliente ──HTTPS──▶ API Gateway ──▶ Servicio de Trabajos ──▶ PostgreSQL (trabajos, outbox)
                    (auth, límites     (valida, Idempotency-Key,        │
                     de tasa, 429)      guarda + outbox)                 ▼
                                                            Relé de outbox ──▶ Cola / Log (RabbitMQ o Kafka)
                                                                                     │      │ (reintentos con backoff)
                                                                      ┌──────────────┘      └──▶ DLQ
                                                                      ▼
                                                  Workers (N réplicas Docker, consumidor idempotente)
                                                     │ resultados ▶ PostgreSQL / almacenamiento de objetos
                                                     └ caché y límites ▶ Redis
        Prometheus ◀─ /metrics de todos ── Grafana (RED + lag + DLQ + SLO)   ·   OpenTelemetry (trazas)   ·   GitHub Actions (CI/CD)
```
Flujo: el cliente envía el trabajo con `Idempotency-Key` → la API lo **guarda y escribe el evento en el outbox en la misma transacción** → responde `202 Accepted` con un `id` → el relé lo publica → un worker lo toma, lo ejecuta (**idempotente**), guarda el resultado y confirma → el cliente consulta `GET /trabajos/{id}` (o recibe un *webhook* firmado).

**MVP (obligatorio)**
- **API Gateway** con autenticación, **límite de tasa** (`429` + `Retry-After`) y `Idempotency-Key` en la creación de trabajos.
- **Cola o log** (RabbitMQ **o** Kafka) con *ack* explícito; estados del trabajo: `pendiente → en_proceso → completado | fallido | muerto`.
- **Workers en contenedores Docker**, escalables con `docker compose up --scale worker=N`; apagado elegante con `SIGTERM`.
- **PostgreSQL** (trabajos, resultados, outbox, migraciones versionadas) **+ Redis** (límites de tasa, caché de estado).
- **Reintentos con backoff exponencial + jitter** y **DLQ** tras N intentos; **consumidor idempotente** (un trabajo repetido no repite el efecto).
- **CI/CD con GitHub Actions:** tests, linter, escaneo de dependencias/secretos, construcción de imágenes etiquetadas con el SHA y despliegue a un entorno de *staging*.
- **Observabilidad:** `/metrics` (RED + profundidad de cola + lag + DLQ + duración por tipo de trabajo), **dashboard de Grafana** con esos paneles y logs JSON con `trace_id`.

**Nivel avanzado**
- **Despliegue en Kubernetes** (Deployment con *probes*, HPA por *lag* con KEDA, *PodDisruptionBudget*) ⚠️.
- **Trazas con OpenTelemetry** de API → cola → worker, con propagación de `traceparent` en los mensajes.
- **Infraestructura como código con Terraform** (red, base de datos gestionada, cola o cluster) ⚠️.
- **Exactly-once efectivo demostrado** con pruebas de caos (matar workers en mitad de un trabajo, duplicar mensajes, reiniciar el broker) y un informe con los resultados.
- Prioridades de trabajo (colas separadas), *webhooks* firmados con reintentos, **saga** para trabajos de varios pasos con compensación, **SLO con alerta de tasa de quema**.

**Estructura sugerida**
```
plataforma-async/
├── api/            {app/, tests/, Dockerfile}        # gateway + servicio de trabajos
├── worker/         {app/, tests/, Dockerfile}        # consumidor idempotente, reintentos, métricas
├── relay/          # relé del outbox (puede vivir en el servicio de trabajos)
├── migrations/     {0001_trabajos.sql, 0002_outbox.sql, ...}
├── infra/          {docker-compose.yml, k8s/, terraform/}
├── observabilidad/ {prometheus.yml, alertas.yml, grafana/dashboards/*.json}
├── docs/           {DISENO.md (design doc), ADR/, RUNBOOK.md, SLO.md, CAOS.md, POSTMORTEM-01.md}
├── .github/workflows/ci.yml
└── README.md       # arranque con un comando, decisiones, límites conocidos, capturas del dashboard
```

**SLOs sugeridos (defínelos en `docs/SLO.md`)**
- *Disponibilidad de aceptación:* 99,9 % de los `POST /trabajos` válidos devuelven `2xx`/`429` en < 300 ms.
- *Fiabilidad de procesamiento:* 99,5 % de los trabajos válidos terminan en < 60 s; **0 trabajos perdidos**; **0 efectos duplicados**.
- Alertas por **tasa de quema** (14,4× en 1 h y 6× en 6 h) y por **edad del mensaje más antiguo** de la cola.

**Pruebas de caos obligatorias (`docs/CAOS.md`).** Para cada una escribe hipótesis → experimento → resultado → corrección: (1) `docker kill` de un worker procesando; (2) enviar el mismo trabajo 5 veces con la misma `Idempotency-Key`; (3) reiniciar el broker con trabajos en vuelo; (4) bajar PostgreSQL 30 s (¿la API falla rápido? ¿se recupera?); (5) un «trabajo veneno» que siempre falla (¿acaba en la DLQ sin frenar a los demás?); (6) una ráfaga que supera 10× la capacidad (¿hay `429`/contrapresión o se cae todo?).

**Criterios de aceptación**
1. `docker compose up` levanta API, workers, base de datos, Redis, broker, Prometheus y Grafana; un tercero puede seguir tu README.
2. Enviar 10 000 trabajos con workers matados al azar termina con **exactamente 10 000 efectos** (menos los venenosos, que están en la DLQ) y ninguno duplicado; hay un script que lo verifica.
3. Al escalar de 1 a 5 workers el rendimiento sube de forma medible; documenta dónde deja de escalar y por qué.
4. El dashboard muestra tasa, errores, latencia (p50/p95/p99), profundidad de cola, *lag* y DLQ; hay al menos **una alerta real** disparada en un experimento.
5. La CI está en verde, construye y publica la imagen etiquetada por SHA y despliega a *staging*.
6. `docs/DISENO.md` sigue la plantilla (requisitos, estimación con números, alternativas descartadas, trade-offs) y `docs/POSTMORTEM-01.md` analiza un fallo **que provocaste** con el formato sin culpa.
7. Sé explicar en 10 minutos qué pasa si se cae **cada** componente.

### 4.1 La especificación ejecutable del proyecto
Igual que en la fase anterior, el núcleo verificable es Python: este bloque simula **de extremo a extremo** el contrato de la plataforma —admisión con límite de tasa, cola con reentrega, workers que mueren en mitad del trabajo, reintentos, DLQ e idempotencia— y comprueba las invariantes de los criterios 2 y 7. Tu implementación real (con RabbitMQ/Kafka y PostgreSQL) debe cumplir **las mismas invariantes**; los Labs 4 y 5 son las piezas.

> **Un matiz que enseña la simulación:** un trabajo *bueno* puede acabar en la DLQ si pierde su `ack` cuatro veces seguidas, **aunque su efecto ya se aplicó**. La DLQ significa «el sistema se rindió con este mensaje», no «el efecto no ocurrió». Por eso el *redrive* desde la DLQ también debe pasar por el consumidor idempotente, y por eso conviene que `max_entregas` sea holgado (p. ej. 5–10) y que cada entrada de la DLQ conserve el motivo del último fallo.

```python
import random
from collections import Counter, deque

class Cola:
    """Cola con 'visibilidad': un mensaje entregado y no confirmado reaparece; tras max_entregas va a la DLQ."""
    def __init__(self, max_entregas=4):
        self.pend, self.en_vuelo, self.muertos = deque(), {}, []
        self.entregas, self.n, self.max_entregas = Counter(), 0, max_entregas
    def enviar(self, cuerpo):
        self.n += 1
        self.pend.append((self.n, cuerpo))
    def recibir(self):
        while self.pend:
            mid, cuerpo = self.pend.popleft()
            if self.entregas[mid] >= self.max_entregas:
                self.muertos.append((mid, cuerpo))                  # DLQ
                continue
            self.entregas[mid] += 1
            self.en_vuelo[mid] = (mid, cuerpo)
            return mid, cuerpo
        return None
    def confirmar(self, mid):
        self.en_vuelo.pop(mid, None)
    def vencer_visibilidad(self):
        self.pend.extend(self.en_vuelo.values())
        self.en_vuelo.clear()

def simular(semilla, idempotente=True, n_jobs=200, p_caida=0.25, p_veneno=0.05):
    rnd = random.Random(semilla)
    cola, aceptados = Cola(), set()
    resultados, efectos, metricas = {}, Counter(), Counter()
    fichas, capacidad, recarga = 10.0, 10.0, 2.0                  # token bucket del gateway
    por_enviar = deque((f"job-{i}", "veneno" if rnd.random() < p_veneno else "ok") for i in range(n_jobs))
    venenosos = {j for j, t in por_enviar if t == "veneno"}
    tick = 0
    while (por_enviar or cola.pend or cola.en_vuelo) and tick < 20000:
        tick += 1
        fichas = min(capacidad, fichas + recarga)
        for _ in range(min(5, len(por_enviar))):                  # el cliente envía hasta 5 por tick
            if fichas < 1:
                metricas["429"] += 1                              # contrapresión: reintentará con el MISMO job_id
                break
            jid, tipo = por_enviar.popleft()
            fichas -= 1
            if jid in aceptados:
                continue                                          # Idempotency-Key: ya aceptado, no se duplica
            aceptados.add(jid)
            cola.enviar((jid, tipo))
        m = cola.recibir()                                        # un worker toma un mensaje
        if m is None:
            cola.vencer_visibilidad()
            continue
        mid, (jid, tipo) = m
        if tipo == "veneno":
            metricas["fallos"] += 1
            cola.vencer_visibilidad()                             # falla: no confirma, reaparecerá
            continue
        if not idempotente or jid not in resultados:
            efectos[jid] += 1                                     # EL EFECTO (cobrar, enviar correo, generar el PDF)
            resultados[jid] = f"resultado-{jid}"
        if rnd.random() < p_caida:
            metricas["caidas"] += 1                               # el worker muere DESPUÉS del efecto y ANTES del ack
            cola.vencer_visibilidad()
            continue
        cola.confirmar(mid)
        metricas["procesados"] += 1
    return cola, aceptados, venenosos, efectos, metricas, tick

for semilla in range(10):
    cola, aceptados, venenosos, efectos, metricas, tick = simular(semilla)
    buenos = aceptados - venenosos
    dlq = {c[1][0] for c in cola.muertos}
    extra = dlq - venenosos                                         # trabajos BUENOS que perdieron su ack 4 veces seguidas
    assert tick < 20000 and not cola.pend and not cola.en_vuelo     # el sistema se vacía solo
    assert venenosos <= dlq                                         # todo veneno termina en la DLQ (no bloquea a los demás)
    assert all(efectos[j] == 1 for j in buenos)                     # EXACTAMENTE un efecto por trabajo válido (también los de la DLQ)
    assert not any(efectos[j] for j in venenosos)                   # el veneno jamás produce efecto
    assert metricas["procesados"] == len(buenos) - len(extra)       # procesados con ack + «rescatables» en la DLQ = todos
    assert metricas["429"] > 0                                      # hubo contrapresión real
    assert len(aceptados) == 200                                    # nada se perdió en la admisión

# Sin consumidor idempotente, la misma ejecución DUPLICA efectos: es lo que el proyecto debe evitar
_, _, _, efectos_mal, metricas_mal, _ = simular(0, idempotente=False)
assert max(efectos_mal.values()) > 1 and metricas_mal["caidas"] > 0
cola, aceptados, venenosos, efectos, metricas, tick = simular(0)
print(f"{len(aceptados)} aceptados · {metricas['procesados']} procesados · {len(cola.muertos)} en DLQ · "
      f"{metricas['caidas']} caídas de worker · {metricas['429']} rechazos 429 · {tick} ticks")
```

## 5. Evaluación de cierre de fase
1. Los 9 módulos del campus marcados en `index.html`.
2. `python ejercicios/fase_05/verificar_fase_05.py` → **6/6 laboratorios** (369 tests).
3. Quiz de la Fase 5 con ≥ 80 %.
4. **Proyecto** publicado en GitHub, con `docker compose up` funcionando, CI en verde, dashboard de Grafana (captura) y `docs/CAOS.md` con los 6 experimentos.
5. **Design Doc** completo del proyecto y **dos casos de System Design** resueltos por escrito con estimaciones (por ejemplo, el acortador de URLs y un sistema de notificaciones) y revisados por otra persona.
6. **Postmortem sin culpa** de un fallo que provocaste, con acciones cerradas.
7. **Entrevista simulada** de 45 min de System Design (grabada o con un compañero) y una revisión crítica de tu propio diseño anotando tres compromisos que aceptaste.

---

## Errores típicos de este módulo
| Error | Por qué ocurre | Cómo evitarlo |
|---|---|---|
| Alertar por CPU/memoria en vez de por síntomas | Es lo fácil de medir | SLO + tasa de quema; alertas accionables con runbook |
| Percentiles promediados entre instancias | Parece razonable | Sumar cubetas del histograma y calcular el cuantil después |
| `user_id` o URL como etiqueta de métrica | Se quiere «ver todo» | Etiquetas de baja cardinalidad; el detalle va a logs/trazas |
| Logs de texto libre y sin identificador de petición | Se escribe para humanos | JSON + `request_id`/`trace_id`; filtrar datos sensibles |
| SLO del 100 % o sin presupuesto de error | Perfeccionismo | Elegir un SLO realista y usar el presupuesto para decidir |
| Alertar sin runbook ni dueño | «Ya lo veremos» | Cada alerta tiene runbook, severidad y a quién escalar |
| Investigar la causa antes de mitigar | Curiosidad técnica | Mitigar primero (revertir, desviar), analizar después |
| Postmortem que busca culpables | Cultura | Formato sin culpa; acciones sobre el sistema con fecha |
| Diseñar sin estimar | «Ya lo escalaremos» | Estimar QPS, almacenamiento y pico antes de elegir la arquitectura |
| Resolver con tecnología de moda sin justificar | Sesgo de novedad | Nombrar alternativas y el compromiso; empezar simple |
| Proyecto sin pruebas de caos | Solo se prueba el camino feliz | Matar workers, duplicar mensajes, reiniciar el broker **a propósito** |
| No medir antes de optimizar | Intuición | Perfila, mide p99 y encuentra el cuello de botella real |

## Ejercicios guiados
1. **Instrumenta un servicio (Lab 6).** Toma cualquier API de la Fase 4, añade un `Registro` con contador de peticiones (etiquetas `metodo`, `ruta_plantilla`, `codigo`), histograma de latencia y *gauge* de peticiones en vuelo; sirve `/metrics` con `exponer()` y valida la salida con `parsear_exposicion`. ¿Qué pasa si usas la URL real (con ids) como etiqueta? Cuenta las series.
2. **Calcula un SLO (Lab 6).** Para tu servicio, elige un SLI de disponibilidad y uno de latencia, fija un SLO, calcula el presupuesto en minutos, y simula un incidente (5 % de errores durante 10 min): ¿cuánto presupuesto consume? ¿Qué alerta multiventana dispara y cuándo?
3. **Del síntoma a la causa.** Con un servicio que expones, genera una degradación artificial (un `sleep` aleatorio en una dependencia). Encuentra el culpable usando solo el dashboard, los logs por `request_id` y una traza. Escribe el camino que seguiste (síntoma → hipótesis → evidencia).
4. **System Design por escrito.** Diseña un **sistema de notificaciones** (correo, SMS, push) para 50 M de usuarios: estimación, API, cola con prioridades, reintentos con *backoff*, deduplicación, límites por usuario, plantillas, métricas. Marca tres compromisos.
5. **El feed con números.** Reproduce el bloque de fan-out con tus propios supuestos (seguidores medios, celebridades). ¿A partir de cuántos seguidores cambias de *push* a *pull* para un autor? ¿Qué umbral usarías y por qué?
6. **Ejecuta el contrato (sección 4.1).** Ajusta `p_caida`, `p_veneno` y el límite de la cola; añade un `Idempotency-Key` con colisión (dos trabajos distintos con la misma clave) y decide qué debe responder la API. Añade una métrica de *edad del mensaje más antiguo* y úsala para una alerta.
7. **Postmortem simulado.** Provoca en tu proyecto un fallo real (p. ej. un worker sin `try/finally` que no confirma y satura la cola) y redacta el postmortem con la plantilla, medido contra tu SLO.

## Preguntas de entrevista
1. ¿Diferencia entre monitoreo y observabilidad? ¿Cuándo son suficientes las métricas y cuándo necesitas trazas?
2. ¿Qué es la cardinalidad de métricas y cómo puede tumbar tu sistema de monitoreo?
3. ¿Por qué no se pueden promediar percentiles entre servidores? ¿Cómo se agregan correctamente?
4. Define SLI, SLO y SLA con un ejemplo. ¿Qué es el presupuesto de error y cómo cambia las decisiones de un equipo?
5. ¿Qué es la tasa de quema y por qué se alerta con dos ventanas?
6. ¿Por qué un SLO del 100 % es una mala idea? ¿Qué disponibilidad tiene una cadena de 5 servicios al 99,9 %?
7. Tu servicio tiene 10× más errores desde hace 10 minutos. ¿Qué haces en los primeros 15 minutos? (Mitigar antes de entender.)
8. ¿Qué hace que un postmortem sea «sin culpa» y por qué mejora la fiabilidad?
9. Diseña un acortador de URLs. Estima la carga, elige cómo generas los códigos y explica 301 vs 302.
10. Diseña un feed de noticias: ¿push, pull o híbrido? ¿Qué haces con las celebridades?
11. Diseña un limitador de tasa distribuido. ¿Qué pasa si Redis cae?
12. Diseña un chat: ¿cómo garantizas el orden y la entrega sin duplicados a un usuario desconectado?
13. ¿Cómo estimarías cuántos servidores necesitas para 50 000 peticiones por segundo?
14. En un sistema asíncrono, ¿cómo evitas perder un trabajo y cómo evitas ejecutarlo dos veces?

## Cierre del módulo y de la fase
- [ ] Lab 6 completo y `verificar_fase_05.py` en **6/6**.
- [ ] Mi proyecto emite métricas, logs estructurados y trazas, y tiene un dashboard y al menos una alerta real.
- [ ] Tengo un SLO con presupuesto de error y alertas por tasa de quema documentados.
- [ ] Resolví por escrito al menos dos casos de System Design con estimaciones y compromisos explícitos.
- [ ] Hice los 6 experimentos de caos y un postmortem sin culpa.
- [ ] Puedo explicar qué pasa en mi sistema si se cae **cada** componente.

🎓 **Fin de la Fase 5.** Ahora puedes diseñar, construir y operar sistemas que escalan y toleran fallos: el perfil de un ingeniero **Mid–Senior**. La Fase 6 añade especialización (una ruta profunda), ingeniería con IA y la preparación de entrevistas.

⬅️ [Módulo 3 — Contenedores, Kubernetes, IaC y CI/CD](modulo_03.md) · ➡️ [Fase 6](../fase_06/README_FASE.md) *(se genera en la Entrega 6)*
